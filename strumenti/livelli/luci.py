"""Le ombre delle nuvole che passano (Bru: "un'animazione di luci e ombre che dia dinamicita' alla scena, tipo ombre di
nuvole che passano"; poi: "le ombre sembrano fumo"; poi, con l'immagine 150: "le nuvole vanno migliorate ... mi
piacerebbe le ombre fossero simili").

Ogni ombra e' una delle quattro nuvole dell'immagine 150 (terreni/nuvole_forme.png, fatta da nuvole_bru.py): il cumulo
con la cupola grande, le gobbe sul giro e il fondo quasi piatto, coi lobi dentro. L'ombra ha due toni come la nuvola ha
la cima bianca e il sotto azzurro: dove la nuvola e' bianca o azzurra l'ombra e' piu' leggera, nelle pieghe fra i lobi
e sotto (dove la nuvola e' blu) e' piena. Le nuvole sono messe alla misura del gioco con i bordi a scaletta puliti del
pixel art (ammorbidite, scalate e tagliate a meta'), niente retino, niente contorno; grandi e piccole, qualcuna girata,
e fra l'una e l'altra tanto sereno.
nuvole_ombra.png e' la tessera da moltiplicare sopra tutta la scena: dentro le nuvole il colore scende un poco tirando
al blu (toglie piu' rosso che blu: il prato all'ombra va verso il verde-blu, come nelle rampe di Bru), fuori e' bianca
(non cambia niente). Si ripete senza giunture (le nuvole fanno il giro della tessera), grande 768: piu' della mappa in
altezza.
uso: luci.py cartella_terreni [anteprima.png [mappa.png]]"""
import os
import sys

import numpy as np
from PIL import Image

T = 768
OMBRA = (178, 200, 248)            # il tono pieno (da moltiplicare): toglie piu' rosso, quasi niente blu
LEGGERA = (198, 214, 250)          # il tono leggero, dove la nuvola e' bianca o azzurra (quasi quello di prima)
VENTO = (14, 5)                    # lo stesso della pagina
# quale nuvola di nuvole_forme.png (dalla piu' grande), quanto grande, se girata
NUVOLE = [(0, 1.3, False), (1, 1.3, True), (2, 1.3, False), (3, 1.3, True), (1, 0.85, False), (3, 0.8, False)]
STACCO = 48                        # il sereno minimo fra due nuvole
MINIMO = 24                        # le macchie di un tono piu' piccole di cosi' prendono il tono attorno


def forme(fp):
    a = np.asarray(Image.open(fp))
    vuote = (a == 0).all(0)
    out, x = [], 0
    while x < a.shape[1]:
        if vuote[x]:
            x += 1
            continue
        x1 = x
        while x1 < a.shape[1] and not vuote[x1]:
            x1 += 1
        c = a[:, x:x1]
        ys = np.nonzero((c > 0).any(1))[0]
        out.append(c[ys.min():ys.max() + 1])
        x = x1
    return out


def _disco(r):
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return [(dy, dx) for dy, dx in zip(yy.ravel(), xx.ravel()) if dy * dy + dx * dx <= r * r + r]


def _liscia(m, r):
    # via le punte e le tacche piccole del bordo: chiude e riapre col disco di raggio r
    def allarga(a):
        o = np.zeros_like(a)
        for dy, dx in _disco(r):
            o |= np.roll(np.roll(a, dy, 0), dx, 1)
        return o

    def stringi(a):
        o = np.ones_like(a)
        for dy, dx in _disco(r):
            o &= np.roll(np.roll(a, dy, 0), dx, 1)
        return o
    return allarga(stringi(stringi(allarga(m))))


def _in_scala(m, s, r):
    # una maschera dell'immagine alla misura del gioco coi bordi lisci a scaletta: ammorbidita (tre volte 3x3, i lobi
    # tondi senza le tacche dell'immagine), scalata bilineare, tagliata a meta', poi senza punte e tacche (raggio r)
    f = np.pad(m.astype(float), 6)
    for _ in range(3):
        f = sum(np.roll(np.roll(f, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9.0
    h, w = f.shape
    im = Image.fromarray((f * 255).astype(np.uint8)).resize((round(w * s), round(h * s)), Image.BILINEAR)
    return _liscia(np.asarray(im) > 127, r)


def _macchie(m):
    # le componenti 4-connesse di m: etichette e grandezze
    h, w = m.shape
    lab = np.zeros((h, w), int)
    n, gr = 0, [0]
    for y0, x0 in zip(*np.nonzero(m)):
        if lab[y0, x0]:
            continue
        n += 1
        lab[y0, x0] = n
        pila, k = [(y0, x0)], 0
        while pila:
            y, x = pila.pop()
            k += 1
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and m[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n
                    pila.append((yy, xx))
        gr.append(k)
    return lab, np.array(gr)


def nuvola(c, s, girata):
    """la nuvola c (classi 1 bianco, 2 azzurro, 3 blu) alla misura s: tutta, e dove l'ombra e' piena"""
    if girata:
        c = c[:, ::-1]
    tutta = _in_scala(c > 0, s, 2)
    piena = _in_scala(c == 3, s, 1) & tutta
    # via le macchie piccole di un tono dentro l'altro: i lobi restano tondi e larghi
    for _ in range(2):
        lab, gr = _macchie(piena)
        piena &= gr[lab] >= MINIMO
        lab, gr = _macchie(tutta & ~piena)
        piena |= tutta & (gr[lab] < MINIMO) & (lab > 0)
    return tutta, piena


def _giro(a, y, x):
    # gli indici della tessera per un riquadro messo in (y, x): fanno il giro
    h, w = a.shape
    return np.ix_((np.arange(h) + y) % T, (np.arange(w) + x) % T)


def tessera(seme=11):
    qui = os.path.dirname(os.path.abspath(__file__))
    nuv = forme(os.path.join(qui, '..', '..', 'art', 'livelli', 'terreni', 'nuvole_forme.png'))
    rng = np.random.default_rng(seme)
    tutta_t = np.zeros((T, T), bool)
    piena_t = np.zeros((T, T), bool)
    vicino = np.zeros((T, T), bool)
    for k, s, girata in NUVOLE:
        tutta, piena = nuvola(nuv[k], s, girata)
        h, w = tutta.shape
        # attorno alla nuvola il sereno: il suo riquadro allargato di STACCO
        for _ in range(4000):
            y, x = rng.integers(0, T, 2)
            ix = _giro(np.zeros((h + 2 * STACCO, w + 2 * STACCO)), y - STACCO, x - STACCO)
            if not vicino[ix].any():
                break
        vicino[ix] = True
        ix = _giro(tutta, y, x)
        tutta_t[ix] |= tutta
        piena_t[ix] |= piena
    out = np.full((T, T, 3), 255, np.uint8)
    out[tutta_t] = LEGGERA
    out[piena_t] = OMBRA
    return out, tutta_t


if __name__ == '__main__':
    TER = sys.argv[1]
    ombra, m = tessera()
    Image.fromarray(ombra).save(os.path.join(TER, 'nuvole_ombra.png'), optimize=True)
    if len(sys.argv) > 2:
        # anteprima: la tessera sopra la mappa (o un prato piatto), per vedere le forme e le giunture
        if len(sys.argv) > 3:
            sotto = np.asarray(Image.open(sys.argv[3]).convert('RGB')).astype(float)
        else:
            sotto = np.zeros((2 * T, 2 * T, 3)); sotto[:] = (161, 220, 110)
        h, w = sotto.shape[:2]
        o = np.tile(ombra, (h // T + 1, w // T + 1, 1))[:h, :w].astype(float) / 255.0
        Image.fromarray((sotto * o).astype(np.uint8)).save(sys.argv[2])
    print('tessera', T, 'x', T, 'nuvole %.0f%%' % (100 * m.mean()))
