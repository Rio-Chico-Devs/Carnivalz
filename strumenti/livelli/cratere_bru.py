"""Il cratere del masso ricalcato dal disegno di Bru (dicembre 2026: "rifai il cratere e meteora, ricalca qua la scena,
non inserire le parti piu' scure segnalate, togli anche quelle non segnalate dello stesso colore").

Il disegno (1024x1024, non nel repo) e' la scena del masso vista a ingrandimento 2: ridotto a meta' combacia con la
scena (il cratere, le fiale, il sasso che levita) a partire da OFF. Al posto della piattaforma alta (la pietra, la
rupe, la scaletta) c'e' la sua radura di terra col cratere e la meteora, nel terreno.
  - l'erba e' la nostra: il prato della zona rifatto dal suo seme (sotto la piattaforma non c'era), uguale pixel per
    pixel al prato attorno;
  - la terra e' il disegno ridotto a meta' (BOX) a toni piatti, senza le macchie e le crepe piu' scure (rifatte con
    la terra attorno); i sassolini coi nostri grigi;
  - il cratere e la meteora (Bru: "migliora la grafica del meteorite"; il ricalco veniva a chiazze): il nostro
    cratere, pixel art netta con la stessa forma del disegno (che ne e' la copia), coi colori del disegno
    (RAMPA_CRATERE: i suoi azzurri e verdi, piu' contrasto), senza il filo scuro attorno all'orlo e senza le crepe
    scure che escono nella terra;
  - la meteora (le due meta' che spuntano dal cratere) e' anche un pezzo, col piede alla base: Lei ci passa dietro;
  - le fiale e il sasso che levita restano i nostri pezzi: nel disegno al loro posto va la terra o l'erba attorno;
  - dove si cammina: la radura e il prato, tranne il cratere e sotto il sasso che levita.
Parte dalle mappe del masso del commit BASE (con la piattaforma), percio' si puo' rifare quante volte si vuole.

  /usr/bin/python3 -I strumenti/livelli/cratere_bru.py DISEGNO.jpg [anteprima_dir]
"""
import io
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import scene_pianure as sp        # noqa: E402
import pozze as pz                # noqa: E402
import erba_collina                # noqa: E402

LIV = sp.LIV
REPO = os.path.abspath(os.path.join(QUI, '..', '..'))
BASE = '36924e0'                  # le mappe del masso con la piattaforma, prima di questo script
OFF = (625, 18)                   # dove cade nella scena l'angolo del disegno ridotto a meta'
H, W = 720, 1280
FIALE = [('pezzi/pianure/fiala_1.png', 968, 322, 6, 14), ('pezzi/pianure/fiala_2.png', 988, 330, 6, 14)]
VOLANTE = ('pezzi/volante/volante_uno_fotogrammi.png', 48, 1060, 280, 30, 99)   # foglio, n, piede, punto del piede
SOTTO = (18, 8)                   # l'ovale dei passi chiusi sotto il sasso che levita (sassi_volanti.py)
CRATERE = 'pezzi/pianure/cratere.png'
METEORA = 'pezzi/pianure/meteora_bru.png'
# la meteora: le due meta' sopra l'orlo di dietro del cratere (il pezzo, col piede alla base); sotto Lei non ci va
SAGOMA = [(836, 253), (836, 240), (842, 231), (849, 224), (855, 220), (860, 223), (865, 231), (868, 236), (897, 236),
          (900, 229), (905, 224), (910, 220), (916, 224), (924, 231), (930, 238), (936, 245), (936, 253)]
PIEDE = (883, 290)
DIETRO = 241                      # sopra questa riga, fra le due meta', si passa dietro la meteora
X0C, Y0C = 788, 220               # dove sta il nostro cratere (cratere.png) nella scena
RAMPA_CRATERE = {(47, 41, 67): (28, 40, 48), (55, 60, 82): (46, 66, 72), (30, 84, 53): (38, 74, 60),
                 (73, 106, 104): (78, 108, 104), (124, 134, 122): (122, 140, 132), (161, 162, 156): (162, 174, 167),
                 (191, 192, 186): (198, 210, 202), (222, 223, 216): (234, 248, 238), (255, 186, 210): (78, 108, 104)}
SCURI = [(28, 40, 48), (46, 66, 72), (38, 74, 60)]
SCURO = 108                       # la terra piu' scura di cosi' (le macchie, le crepe) non c'e' (Bru)
LUM = np.array([0.299, 0.587, 0.114])


def dal_git(nome):
    r = subprocess.run(['git', '-C', REPO, 'show', '%s:art/livelli/%s' % (BASE, nome)], capture_output=True,
                       check=True)
    return r.stdout


def disegno(percorso):
    """il disegno a meta', messo nella scena; e dove c'e'"""
    d = Image.open(percorso).convert('RGB')
    assert d.size == (1024, 1024), d.size
    h = np.asarray(d.resize((512, 512), Image.BOX)).astype(float)
    D = np.zeros((H, W, 3)); dentro = np.zeros((H, W), bool)
    x0, y0 = OFF
    D[y0:y0 + 512, x0:x0 + 512] = h[:H - y0, :W - x0]
    dentro[y0:y0 + 512, x0:x0 + 512] = True
    return D, dentro


def regione(vecchia, prato):
    """la piattaforma, la sua rupe e la scaletta, e attorno quello che non e' prato del seme (l'ombra della rupe)"""
    alto = sp.piattaforma(H)
    R = alto.copy()
    for k in range(1, 52):
        R[k:] |= alto[:-k]
    R[368:448, 676:700] = True
    R = pz.gonfia(R, 3)
    diversa = np.any(vecchia != prato, axis=-1)
    attorno = pz.gonfia(R, 10) & diversa
    lab, _ = nd.label(R | attorno)
    tieni = np.unique(lab[R])
    return np.isin(lab, tieni[tieni > 0])


def sagome_pezzi():
    """dove nel disegno ci sono i nostri pezzi (le fiale, il sasso che levita coi sassolini): li' va il terreno"""
    m = np.zeros((H, W), bool)
    for (f, x, y, px, py) in FIALE:
        a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA'))[..., 3] > 0
        h, w = a.shape
        m[y - py:y - py + h, x - px:x - px + w] |= a
    f, n, x, y, px, py = VOLANTE
    s = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA'))[..., 3] > 0
    w = s.shape[1] // n
    u = np.zeros((s.shape[0], w), bool)
    for i in range(n):
        u |= s[:, i * w:(i + 1) * w]
    m[y - py:y - py + u.shape[0], x - px:x - px + w] |= u
    return pz.gonfia(m, 3)


def rosa(D):
    """le fiale nel disegno (rosa: il rosso alto e il blu quanto il verde)"""
    R_, G_, B_ = D[..., 0], D[..., 1], D[..., 2]
    m = (R_ > 150) & (R_ - G_ > 35) & (B_ >= G_ - 12)
    m &= np.zeros_like(m) | True
    m[:290] = False; m[350:] = False; m[:, :950] = False; m[:, 1010:] = False
    return pz.gonfia(m, 3)


def classi(D):
    """0 erba, 1 terra, 2 pietra"""
    R_, G_, B_ = D[..., 0], D[..., 1], D[..., 2]
    c = np.full((H, W), 2, int)
    c[(R_ > G_ + 12)] = 1
    c[(G_ > R_ + 12) & (G_ > B_ + 12)] = 0
    return c


def vicini_noti(c, buco):
    """i pixel nel buco prendono la classe del pixel noto piu' vicino"""
    _, (iy, ix) = nd.distance_transform_edt(buco, return_indices=True)
    return c[iy, ix]


def cratere_netto():
    """il nostro cratere coi colori del disegno, senza il filo scuro attorno all'orlo e le crepe che escono (la
    sagoma della meteora in alto resta col suo bordo scuro)"""
    a = np.asarray(Image.open(os.path.join(LIV, CRATERE)).convert('RGBA'))
    op = a[..., 3] > 0
    h, w = op.shape
    v = np.zeros((h, w, 3), np.uint8)
    for k, t in RAMPA_CRATERE.items():
        v[np.all(a[..., :3] == k, -1) & op] = t
    scuri = np.zeros((h, w), bool)
    for k in SCURI:
        scuri |= np.all(v == k, -1)
    yy, xx = np.mgrid[0:h, 0:w]
    tieni = (yy + Y0C < 250) & (xx + X0C >= 834) & (xx + X0C <= 938)
    croce = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)
    for giro in range(5):
        if giro == 0:
            via = op & ~nd.binary_erosion(op, croce)
        else:
            via = op & (nd.convolve(op.astype(int), np.ones((3, 3), int), mode='constant') - 1 <= 2)
        via &= scuri & ~tieni
        if not via.any():
            break
        op = op & ~via
    lab, n = nd.label(op, np.ones((3, 3), bool))          # i pezzetti rimasti staccati (le punte delle crepe) via
    if n > 1:
        op = lab == np.argmax(np.bincount(lab.ravel())[1:]) + 1
    sc = np.zeros((H, W, 3), np.uint8); m = np.zeros((H, W), bool)
    sc[Y0C:Y0C + h, X0C:X0C + w] = v; m[Y0C:Y0C + h, X0C:X0C + w] = op
    return sc, m


def pulisci(q, quanti, volte):
    """pz.moda, ma un pixel non prende mai il 'fuori' (-1): al bordo resta il suo"""
    m = pz.moda(q, quanti, volte)
    return np.where((m < 0) & (q >= 0), q, m)


def poligono(punti):
    from PIL import ImageDraw
    im = Image.new('L', (W, H), 0)
    ImageDraw.Draw(im).polygon(punti, fill=255, outline=255)
    return np.asarray(im) > 0


def scrivi(out, c, R, cratere):
    """la mappa, il prato, i passi, il pezzo della meteora e i pezzi della zona"""
    Image.fromarray(out).save(os.path.join(LIV, 'masso.png'))
    pr = np.asarray(Image.open(io.BytesIO(dal_git('masso_prato.png'))).convert('RGBA')).copy()
    pr[R] = 0
    pr[R & (c == 0)] = 255
    Image.fromarray(pr, 'RGBA').save(os.path.join(LIV, 'masso_prato.png'))
    # dove si cammina: tutta la radura e il prato; non nella conca del cratere (dietro la meteora si'), non sotto il
    # sasso che levita
    pa = np.asarray(Image.open(io.BytesIO(dal_git('masso_passi.png'))).convert('RGBA')).copy()
    pa[R] = 255
    blocco = nd.binary_opening(cratere, np.ones((5, 5), bool))
    blocco[:DIETRO, SAGOMA[0][0]:SAGOMA[-1][0] + 1] = False
    blocco = nd.binary_fill_holes(blocco)
    Y, X = np.mgrid[0:H, 0:W]
    f, n, x, y, px, py = VOLANTE
    sotto = ((X - x) / SOTTO[0]) ** 2 + ((Y - y) / SOTTO[1]) ** 2 <= 1
    pa[blocco | sotto] = 0
    Image.fromarray(pa, 'RGBA').save(os.path.join(LIV, 'masso_passi.png'))
    # la meteora
    m = poligono(SAGOMA) & cratere
    ys, xs = np.nonzero(m)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    a = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    a[..., :3] = out[y0:y1, x0:x1]; a[..., 3] = np.where(m[y0:y1, x0:x1], 255, 0)
    Image.fromarray(a, 'RGBA').save(os.path.join(LIV, METEORA))
    fp = os.path.join(LIV, 'masso_pezzi.json')
    pj = json.loads(dal_git('masso_pezzi.json'))
    pj['pezzi'] = [p for p in pj['pezzi'] if p[0] != CRATERE]
    pj['pezzi'].append([METEORA, PIEDE[0], PIEDE[1], int(PIEDE[0] - x0), int(PIEDE[1] - y0)])
    pj['_nota'] += ' Il cratere e la meteora li rifa\' strumenti/livelli/cratere_bru.py (dal disegno di Bru).'
    with open(fp, 'w', encoding='utf-8') as f_:
        json.dump(pj, f_, ensure_ascii=False, indent=1)
        f_.write('\n')
    fz = os.path.join(LIV, 'masso.json')
    z = json.load(open(fz, encoding='utf-8'))
    z['_nota'] = ("La scena del masso gigante: la strada sale dall'albero verso il bivio; accanto, nella radura di terra "
                  "(ricalcata dal disegno di Bru da strumenti/livelli/cratere_bru.py), il cratere col masso spaccato, "
                  "che e' una capsula da trasporto caduta dallo spazio, e le due fiale.")
    with open(fz, 'w', encoding='utf-8') as f_:
        json.dump(z, f_, ensure_ascii=False, indent=1)
        f_.write('\n')
    print('passi chiusi nel cratere', int(blocco.sum()), '- meteora', (x1 - x0, y1 - y0))


def main(percorso, anteprima=None):
    vecchia = np.asarray(Image.open(io.BytesIO(dal_git('masso.png'))).convert('RGB'))
    vecchia = erba_collina.ricolora(vecchia)          # il prato di BASE coi toni di oggi (erba_collina.py)
    segni = []
    p4, _ = sp._prato.prato(H, W, seme=sp.config_masso()['seme'], tav=sp.PRATO, fiori=segni)
    prato = np.rint(p4[3]).astype(np.uint8)
    D, dentro = disegno(percorso)
    R = regione(vecchia, prato)
    lum = D @ LUM

    c = classi(D)
    c[~dentro] = 0                    # oltre il disegno (l'orlo destro della piattaforma) e' prato
    pezzi = sagome_pezzi() | rosa(D)
    c = vicini_noti(c, pezzi)
    c = pz.moda(c, 2, 2)
    # la pietra: il cratere, l'ombra del sasso che levita, i sassolini; il resto (le crepe scure fuori dal cratere,
    # i bordi dei pezzi) torna terra o erba
    lab, n = nd.label(c == 2)
    cratere = lab == lab[283, 881]
    # dentro il cratere niente erba: il muschio scuro nella conca e' del cratere, e i buchi chiusi pure
    chiuso = nd.binary_closing(cratere, np.ones((7, 7), bool))
    cratere = nd.binary_fill_holes(cratere | (chiuso & (c == 0)))
    # i ciuffi d'erba attaccati al cratere sono muschio del cratere
    lab0, _ = nd.label(c == 0)
    for i in np.unique(lab0[pz.gonfia(cratere, 1) & (c == 0)]):
        if i and (lab0 == i).sum() < 60:
            cratere |= lab0 == i
    ombra = lab == lab[283, 1058] if lab[283, 1058] else np.zeros((H, W), bool)
    sassolini = np.zeros((H, W), bool)
    via = np.zeros((H, W), bool)
    for i, sl in enumerate(nd.find_objects(lab), 1):
        m = lab[sl] == i
        if (cratere[sl] & m).any() or (ombra[sl] & m).any():
            continue
        y0_, x0_ = sl[0].start, sl[1].start
        box = (slice(max(0, y0_ - 1), sl[0].stop + 1), slice(max(0, x0_ - 1), sl[1].stop + 1))
        mm = np.zeros((H, W), bool); mm[sl] = m
        tocca_erba = (pz.gonfia(mm[box], 1) & (c[box] == 0)).any()
        grigio = np.ptp(D[sl][m].mean(0)) < 45
        if m.sum() <= 30 and lum[sl][m].mean() > 125 and grigio and not tocca_erba:
            sassolini[sl] |= m
        else:
            via[sl] |= m
    c = np.where(via, -1, c)
    c = vicini_noti(c, via)

    out = vecchia.copy()
    # l'erba: il nostro prato
    out[R & (c == 0)] = prato[R & (c == 0)]
    # la terra: i suoi toni dal disegno, senza i piu' scuri (rifatti con la terra attorno)
    terra = R & (c == 1)
    chiara = terra & (lum >= SCURO)
    tav_t = pz.kmeans(D[chiara].reshape(-1, 3), 2)
    tav_t = tav_t[np.argsort(tav_t @ LUM)]
    qt = np.full((H, W), -1, int)
    qt[chiara] = pz.vicino(D[chiara][:, None], tav_t)[:, 0]
    qt[pezzi] = -1
    qt = pz.riempi(qt, terra & (~chiara | pezzi))
    qt = np.where(terra, pulisci(qt, 2, 2), -1)
    out[terra] = np.rint(tav_t[qt[terra]]).astype(np.uint8)
    # i sassolini coi nostri grigi
    sg = np.array(sp.SASSOLINI, float)
    ss = R & sassolini
    out[ss] = sg[np.clip(((lum[ss] - 110) / 30).astype(int), 0, 3)].astype(np.uint8)
    # il cratere e l'ombra: la loro tavolozza
    pietra = R & (cratere | ombra)
    luce = pietra & (lum >= 185)
    V = np.zeros((H, W), bool); V[235:295, 868:902] = True      # il bagliore e' solo nello spacco della meteora
    luce &= V
    # e il muschio verde scuro nella conca, a parte anche lui (se no finisce nel grigio azzurro)
    muschio = pietra & ~luce & (D[..., 1] > D[..., 0] + 12) & (D[..., 1] > D[..., 2] + 10)
    tav_p = np.concatenate([pz.kmeans(D[pietra & ~luce & ~muschio].reshape(-1, 3), 13),
                            pz.kmeans(D[muschio].reshape(-1, 3), 2), pz.kmeans(D[luce].reshape(-1, 3), 3)])
    qp = np.full((H, W), -1, int)
    qp[pietra] = pz.vicino(D[pietra][:, None], tav_p)[:, 0]
    qp = np.where(pietra, pulisci(qp, 1, 1), -1)
    out[pietra] = np.rint(tav_p[qp[pietra]]).astype(np.uint8)
    # il cratere e la meteora: i nostri, netti, coi colori del disegno; dove il ricalco era cratere e il nostro no, terra
    col, nuovo = cratere_netto()
    buco = R & cratere & ~nuovo
    qt2 = np.where(buco, -1, qt)
    qt2 = pz.riempi(qt2, buco)
    ok = buco & (qt2 >= 0)
    out[ok] = np.rint(tav_t[qt2[ok]]).astype(np.uint8)
    out[nuovo] = col[nuovo]
    cratere = nuovo
    print('terra', [tuple(int(v) for v in t) for t in tav_t])
    print('regione', R.sum(), 'erba', (R & (c == 0)).sum(), 'terra', terra.sum(), 'cratere', (R & cratere).sum(),
          'sassolini', ss.sum())
    if anteprima:
        os.makedirs(anteprima, exist_ok=True)
        box = (600, 130, 1160, 520)
        a = Image.fromarray(vecchia).crop(box); b = Image.fromarray(out).crop(box)
        w, h = a.size
        o = Image.new('RGB', (2 * w + 6, h), (255, 255, 255)); o.paste(a, (0, 0)); o.paste(b, (w + 6, 0))
        o.resize((o.width * 2, o.height * 2), Image.NEAREST).save(os.path.join(anteprima, 'cratere_prima_dopo.png'))
        Image.fromarray(out).save(os.path.join(anteprima, 'masso_nuova.png'))
    scrivi(out, c, R, cratere)
    return out, c, R, cratere


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
