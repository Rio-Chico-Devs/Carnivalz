"""La tela per i disegni che Bru genera con Gemini (28 dicembre 2026: "mi serve un modo per generare scene sempre perfette per la
dimensione del personaggio") e il metro che li riporta alla misura del gioco.

Due file da allegare sempre, col testo di guide/testo.txt:
- guide/1_tela.png: la scena vuota (2752x1536, il doppio del gioco): il buio attorno come nella base, il grigio da dipingere e due
  Lei gia' alla misura giusta, una davanti e una in fondo (stessa grandezza: niente prospettiva);
- guide/2_misure.png: Lei accanto ai nostri pezzi (alberi, porte, lampioni, mobili, casse), alla stessa scala.
Gemini a volte ignora la misura chiesta: non importa, le due Lei restano nel disegno e fanno da metro. Su terreno libero si
tolgono pulite; se finiscono su cose complicate, chiedere a Gemini lo stesso disegno senza le due ragazze.

Per rifare una scena che c'e' gia' ("dammi intanto i disegni della palude"): la scena di prima sta al posto del grigio, col buio
attorno aperto solo sulle uscite e le due Lei su terreno libero (`RIFARE`); il testo e' guide/testo_rifare.txt.

  /usr/bin/python3 strumenti/livelli/tela_gemini.py                              rifa' i due file
  /usr/bin/python3 strumenti/livelli/tela_gemini.py --rifare CARTELLA            scrive li' le scene da rifare (non nel repo)
  /usr/bin/python3 -I strumenti/livelli/tela_gemini.py [--scena NOME] DISEGNO [USCITA.png]      trova le due Lei, dice quanto sono alte, porta il
      disegno alla misura del gioco (Lei 74 px; dimezzato esatto se la scala e' giusta), le toglie rifacendo il terreno
      sotto (rammendo.py) e controlla i tratti (controlli/grana.py)
"""
import io
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [QUI, os.path.join(QUI, '..', 'prova_corsa', 'controlli')]
import rammendo                                  # noqa: E402
from grana import LIMITE, misura                 # noqa: E402

GUIDE = os.path.join(QUI, 'guide')
PEZZI = os.path.join(QUI, '..', '..', 'art', 'livelli', 'pezzi')
LEI = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA')
W, H = 1376, 768                                 # nel gioco; il disegno e' il doppio
SOMIGLIA = .72                                  # le vere stanno sopra 0.85, senza Lei si arriva a 0.60
BUIO, GRIGIO = (11, 14, 20), (128, 128, 128)
MARGINE = (65, 30, 65, 65)                       # sinistra, sopra, destra, sotto: come le stanze della base
PIEDI = ((440, 590), (936, 330))                 # il punto fra i piedi delle due Lei
FILE = (                                         # il foglio delle misure: due file di pezzi, il piede sulla riga
    (318, ('piante138/albero_alto_grande_138', 'LEI', 'piante138/cespuglio_138_3', 'pozze/canne_2', 'pozze/sasso_2', 'pozze/radice_1',
           'LEI', 'casa/lampione_acceso', 'casa/statua_angelo', 'casa/scale_fronte', 'piante138/albero_alto_138')),
    (690, ('meridia/pietra_terra_ingresso', 'LEI', 'casa/interni/porta_doppia', 'casa/interni/libreria', 'casa/interni/letto',
           'squarcio/cassa_legno', 'squarcio/armadietto', 'LEI', 'squarcio/scrivania', 'meridia/taxi', 'base/capsula_crio')),
)

# nome: (zona, commit o None = quella di adesso, uscite nel buio [lato, da, a] in pixel della mappa, piedi delle due Lei nella mappa)
RIFARE = {
    'palude_1_entrata': ('pozze', '56d8a12', (('giu', 420, 640), ('destra', 515, 632)), ((640, 545), (830, 405))),
    'palude_2_ingresso': ('palude_ingresso', None, (('giu', 520, 760),), ((600, 560), (700, 300))),
    'palude_3_rane': ('palude_rane', None, (('giu', 520, 760),), ((600, 560), (700, 300))),
    'palude_4_tartaruga': ('palude_tartaruga', None, (('giu', 520, 760),), ((640, 560), (620, 330))),
}


def doppio(im):
    return im.resize((im.width * 2, im.height * 2), Image.NEAREST)


def tela():
    im = Image.new('RGBA', (W, H), BUIO + (255,))
    im.paste(GRIGIO + (255,), (MARGINE[0], MARGINE[1], W - MARGINE[2], H - MARGINE[3]))
    for x, y in PIEDI:
        im.alpha_composite(LEI, (x - LEI.width // 2, y - 72))
    return doppio(im).convert('RGB')


def misure():
    im = Image.new('RGBA', (W, H), GRIGIO + (255,))
    for y, nomi in FILE:
        pz = [LEI if n == 'LEI' else Image.open(os.path.join(PEZZI, n + '.png')).convert('RGBA') for n in nomi]
        pz = [p.crop(p.getbbox()) for p in pz]
        vuoto = (W - 40 - sum(p.width for p in pz)) / (len(pz) - 1)
        assert vuoto > 8, vuoto
        x = 20.
        for p in pz:
            im.alpha_composite(p, (int(x), y - p.height))
            x += p.width + vuoto
    return doppio(im).convert('RGB')


def mappa(zona, commit):
    nome = 'art/livelli/%s.png' % zona
    if commit is None:
        return Image.open(os.path.join(QUI, '..', '..', nome)).convert('RGB')
    import subprocess
    im = Image.open(io.BytesIO(subprocess.run(['git', '-C', QUI, 'show', commit + ':' + nome], capture_output=True, check=True).stdout))
    a = np.asarray(im.convert('RGB')).copy()
    from erba_collina import NUOVI, VECCHI       # l'erba di allora nei toni di adesso
    for v, n in zip(VECCHI, NUOVI):
        a[(a == v).all(-1)] = n
    return Image.fromarray(a)


def posto(nome):
    """dove comincia la mappa nella tela, e i piedi delle due Lei nella tela"""
    m = mappa(*RIFARE[nome][:2])
    dx, dy = (W - m.width) // 2, 0              # in alto la mappa tocca il bordo: canali e chiome continuano, il buio sta sotto e ai lati
    return m, dx, dy, tuple((x + dx, y + dy) for x, y in RIFARE[nome][3])


def rifare(nome):
    m, dx, dy, piedi = posto(nome)
    a = np.asarray(m)
    giro = np.concatenate([a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)])
    toni, n = np.unique(giro, axis=0, return_counts=True)
    buio = toni[n.argmax()] if n.max() > .5 * n.sum() else np.array([6, 17, 15])      # il buio della scena, o quello del bosco
    t = np.pad(a, ((dy, H - m.height - dy), (dx, W - m.width - dx), (0, 0)), mode='reflect')
    chiuso = np.ones((H, W), bool)
    chiuso[dy:dy + m.height, dx:dx + m.width] = False
    for lato, da, al in RIFARE[nome][2]:
        if lato in ('su', 'giu'):
            chiuso[(slice(0, dy) if lato == 'su' else slice(dy + m.height, H)), dx + da:dx + al] = False
        else:
            chiuso[dy + da:dy + al, (slice(0, dx) if lato == 'sinistra' else slice(dx + m.width, W))] = False
    t[chiuso] = buio
    im = Image.fromarray(t).convert('RGBA')
    for x, y in piedi:
        im.alpha_composite(LEI, (x - LEI.width // 2, y - 72))
    return doppio(im).convert('RGB')


def cerca(dis, piedi=PIEDI):
    """per ogni Lei: quanto e' grande rispetto all'attesa (1 = giusta), quanto somiglia, dov'e' (in pixel del gioco)"""
    a = cv2.resize(np.asarray(dis.convert('RGB')), (W * 2, round(dis.height * W * 2 / dis.width)),
                   interpolation=cv2.INTER_AREA if dis.width > W * 2 else cv2.INTER_CUBIC)
    lei = np.asarray(doppio(LEI)).astype(np.float32)
    alto = a.shape[0] / (H * 2)
    trovate = []
    for x, y in piedi:
        cx, cy = x * 2, int((y - 36) * 2 * alto)
        x0, y0 = max(0, cx - 260), max(0, cy - 260)
        zona = a[y0:cy + 260, x0:cx + 260].astype(np.float32)

        def voti(scale, d):                      # d: 2 a meta' misura (veloce), 1 intero
            z = zona if d == 1 else cv2.resize(zona, None, fx=1 / d, fy=1 / d, interpolation=cv2.INTER_AREA)
            for r in scale:
                q = cv2.resize(lei, None, fx=r / d, fy=r / d, interpolation=cv2.INTER_AREA if r < d else cv2.INTER_LINEAR)
                m = (q[..., 3] > 127).astype(np.float32)
                v = cv2.matchTemplate(z, q[..., :3], cv2.TM_CCOEFF_NORMED, mask=np.dstack([m] * 3))
                v[~np.isfinite(v)] = -1
                _, voto, _, p = cv2.minMaxLoc(v)
                yield voto, r, (x0 + d * (p[0] + q.shape[1] / 2)) / 2, (y0 + d * (p[1] + q.shape[0])) / 2
        r = max(voti(np.arange(.70, 1.45, .03), 2))[1]
        trovate.append(max(voti(np.arange(r - .04, r + .045, .01), 1)))
    return trovate


def porta(dis, r):
    """il disegno alla misura del gioco; entro il 2% la scala e' giusta e si dimezza esatto"""
    r = 1. if abs(r - 1) <= .02 else r
    w = round(W / r)
    return dis.convert('RGB').resize((w, round(dis.height * w / dis.width)), Image.BOX if dis.width == 2 * w else Image.LANCZOS)


def togli(g, piedi, lato=216):
    """via le Lei (e la loro ombra a terra) dal disegno gia' alla misura del gioco: il terreno attorno le ricopre"""
    a = np.asarray(g).copy()
    sagoma = np.asarray(LEI)[..., 3] > 0
    for x, y in piedi:
        x0, y0 = min(max(0, x - lato // 2), g.width - lato), min(max(0, y - 130), g.height - lato)
        p = a[y0:y0 + lato, x0:x0 + lato]
        yy, xx = np.mgrid[y0:y0 + lato, x0:x0 + lato]
        buco = ((xx - x - 4) / 27) ** 2 + ((yy - y) / 9) ** 2 < 1
        sy, sx = yy - (y - 73), xx - (x - 20)
        dentro = (sy >= 0) & (sy < 74) & (sx >= 0) & (sx < 40)
        lei = np.zeros_like(buco)
        lei[dentro] = sagoma[sy[dentro], sx[dentro]]
        buco |= ndimage.binary_dilation(lei, iterations=4)
        colori, q = np.unique(p.reshape(-1, 3), axis=0, return_inverse=True)
        fonti = (~ndimage.binary_dilation(buco, iterations=2))[None]
        q = rammendo.rammenda(q.reshape(lato, lato), colori, buco, ~buco, np.zeros((lato, lato), int), fonti, lato=9)
        a[y0:y0 + lato, x0:x0 + lato] = colori[q]
    return Image.fromarray(a)


if __name__ == '__main__':
    if len(sys.argv) == 1:
        for nome, im in (('1_tela', tela()), ('2_misure', misure())):
            im.save(os.path.join(GUIDE, nome + '.png'), optimize=True)
            print(nome, im.size, os.path.getsize(os.path.join(GUIDE, nome + '.png')) // 1024, 'KB')
        sys.exit()
    if sys.argv[1] == '--rifare':
        for nome in RIFARE:
            rifare(nome).save(os.path.join(sys.argv[2], nome + '.png'), optimize=True)
            print(nome, os.path.getsize(os.path.join(sys.argv[2], nome + '.png')) // 1024, 'KB')
        sys.exit()
    piedi = PIEDI
    if sys.argv[1] == '--scena':
        piedi = posto(sys.argv[2])[3]
        del sys.argv[1:3]
    d = Image.open(sys.argv[1])
    T = cerca(d, piedi)
    for (voto, r, x, y), dove in zip(T, ('davanti', 'in fondo')):
        print('Lei %s: %.0f%% della misura giusta (somiglianza %.2f) in %d,%d' % (dove, 100 * r, voto, x, y))
    buone = [t for t in T if t[0] > SOMIGLIA]
    if not buone:
        sys.exit('Lei non si trova: il disegno non si puo\' misurare')
    if len(buone) == 2 and abs(T[0][1] - T[1][1]) > .05:
        print('attenzione: le due Lei non sono grandi uguali, il disegno ha la prospettiva')
    scala = float(np.average([t[1] for t in buone], weights=[t[0] for t in buone]))
    g = porta(d, scala)
    k = g.width / W
    g = togli(g, [(round(x * k), round(y * k)) for _, _, x, y in buone])
    grossi, nitidezza = misura(g)
    print('disegno %dx%d -> gioco %dx%d; tratti da 3 px in su %.0f%% (%s), nitidezza %.2f' % (
        d.width, d.height, g.width, g.height, grossi, 'pulito' if grossi <= LIMITE else 'troppo grossi', nitidezza))
    if len(sys.argv) > 2:
        g.save(sys.argv[2])
