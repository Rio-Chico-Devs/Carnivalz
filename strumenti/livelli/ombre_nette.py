"""Le ombre delle chiome senza scacchiera (Bru: "quell'effetto tipo pixel si' pixel no, tipo nelle ombre: possiamo
eliminarlo?"). Le ombre delle chiome erano un nucleo pieno, un gradino giu' lungo la rampa del prato, e attorno un anello
largo a scacchiera (un pixel si' e uno no), col confine fra i due a retino. Ora sono sagome piene a un tono: l'ombra
arriva a quattro quinti dell'anello (cosi' resta grande come si vedeva prima), il resto dell'anello torna al sole.
I costruttori le fanno gia' cosi' (pasto_goblin.ombre, ruscello_radenna.ombre); questo ripulisce le mappe gia' fatte
senza rifarle: il prato della zona si rifa' identico col suo seme, la differenza dice di quanti gradini l'ombra lo
scurisce (pixel per pixel), e per ogni gradino:
  - il nucleo (attorno quasi tutto in ombra), il fuori (quasi niente), l'anello in mezzo (a scacchiera);
  - nell'anello e' ombra quello che sta piu' vicino al nucleo che al fuori (con peso: quattro quinti verso il fuori);
  - via i pixel soli rimasti.
Si toccano solo i pixel del prato (non la strada, che strada_zone.py rifa' con le ombre nuove, ne' le cose posate).

  python3 strumenti/livelli/ombre_nette.py [zona ...]
"""
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import prato as _prato             # noqa: E402
import ruscello_radenna as rr      # noqa: E402

LIV = os.path.join(QUI, '..', '..', 'art', 'livelli')
W = 1280
RAMPA = np.array([_prato.TINTE['A'][k] for k in ('profondo', 'scuro', 'medio', 'base', 'luce')])
VERSO_FUORI = 2.2          # nell'anello: ombra se la distanza dal nucleo e' meno di 2.2 volte quella dal fuori
# il prato di ogni zona: (alto, seme, centro del prato torto dell'arrivo o None, righe in piu' sopra)
PRATI = {
    'comparsa': (720, 83, (640, 440), 0),
    'guida': (640, 71, None, 0),
    'pasto': (800, 58, None, 0),
    'ruscello': (800, 23, None, 40),     # il prato del terreno del ruscello: 40 righe sopra la mappa
    'albero': (720, 97, None, 0),
    'masso': (720, 113, None, 0),
}


def prato_rifatto(zona, H):
    alto, seme, centro, sopra = PRATI[zona]
    deforma = None
    if centro:
        import arrivo
        deforma = arrivo.deforma_macchie(centro)
    p4, _ = _prato.prato(alto, W, seme=seme, tav=rr.PRATO, fiori=[], deforma=deforma)
    return p4[3][sopra:sopra + H]


def _indici(img):
    k = np.full(img.shape[:2], -1)
    for i, c in enumerate(RAMPA):
        k[np.all(np.rint(img) == c, -1)] = i
    return k


def _vicini(m):
    p = np.pad(m, 1)
    return p[:-2, 1:-1].astype(int) + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]


def _box(m):
    H, W_ = m.shape
    p = np.pad(m.astype(float), 1)
    return sum(p[1 + dy:1 + dy + H, 1 + dx:1 + dx + W_] for dy in (-1, 0, 1) for dx in (-1, 0, 1))


def gradini_netti(giu, noto):
    """giu: i gradini d'ombra (dove 'noto'); ritorna gli stessi senza scacchiera"""
    nuovo = np.zeros_like(giu)
    prima = np.ones(giu.shape, bool)
    for k in range(1, int(giu.max()) + 1):
        M = noto & (giu >= k)
        quanti = _box(noto)
        dens = np.where(quanti > 0, _box(M) / np.maximum(quanti, 1), 0)
        nucleo = noto & (dens >= 0.8)
        fuori = noto & (dens <= 0.2)
        # l'anello: solo dove c'e' davvero la scacchiera (pixel coi vicini tutti dell'altro tipo); i bordi gia' netti
        # (le ombre ai piedi delle cose) restano come sono
        dentro, noti = _vicini(M), _vicini(noto)
        scacchi = noto & (noti >= 3) & ((M & (dentro == 0)) | (~M & (dentro == noti)))
        vicino = scacchi.copy()
        for _ in range(2):
            vicino |= _vicini(vicino) > 0
        anello = noto & vicino & ~nucleo & ~fuori
        dn = rr._distanza(nucleo, 90).astype(float)
        df = rr._distanza(fuori, 90).astype(float)
        S = (M & ~anello) | nucleo | (anello & (dn < VERSO_FUORI * df)) | (anello & (dn == VERSO_FUORI * df) & M)
        S &= ~(fuori & ~M)
        for _ in range(2):                                   # via i pixel soli (anche quelli rimasti a scacchi)
            dentro, noti = _vicini(S & noto), _vicini(noto)
            S = (S & ~(noto & (dentro <= 1) & (noti >= 3))) | (noto & ~S & (dentro >= 3) & (dentro == noti))
        S &= prima
        nuovo += S
        prima = S
    return nuovo


def scacchi_via(mappa):
    """le altre fasce a scacchiera fra due colori (il fianco della rupe che scurisce verso il basso): ogni pixel della
    fascia prende il colore del lato pieno piu' vicino. Una scacchiera: un pixel coi quattro vicini uguali fra loro e
    diversi da lui, e i quattro in diagonale uguali a lui; conta solo dove ce ne sono tanti insieme"""
    H, W_ = mappa.shape[:2]
    c = mappa[..., 0] * 65536 + mappa[..., 1] * 256 + mappa[..., 2]
    p = np.pad(c, 1, mode='edge')
    su, giu, sx, dx = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
    sc = (su == giu) & (giu == sx) & (sx == dx) & (su != c)
    for d in (p[:-2, :-2], p[:-2, 2:], p[2:, :-2], p[2:, 2:]):
        sc &= d == c
    q = np.pad(sc, 2)
    vic = sum(q[2 + dy:2 + dy + H, 2 + dx:2 + dx + W_] for dy in range(-2, 3) for dx in range(-2, 3))
    fitti = sc & (vic >= 6)
    if not fitti.any():
        return 0
    banda = fitti | (_vicini(fitti) > 0)
    cambiati = 0
    for a, b in {tuple(sorted(t)) for t in zip(c[fitti], su[fitti])}:
        zona = banda & ((c == a) | (c == b))
        da = rr._distanza((c == a) & ~banda, 40)
        db = rr._distanza((c == b) & ~banda, 40)
        nuovo = np.where(da < db, a, np.where(db < da, b, c))
        m = zona & (nuovo != c)
        mappa[m] = np.stack([nuovo[m] // 65536, nuovo[m] // 256 % 256, nuovo[m] % 256], -1)
        cambiati += int(m.sum())
    return cambiati


def pulisci(zona, escludi=None):
    """le ombre del prato della zona senza scacchiera; 'escludi': dove non toccare (la strada)"""
    fm = os.path.join(LIV, zona + '.png')
    mappa = np.asarray(Image.open(fm).convert('RGB')).astype(int)
    H = mappa.shape[0]
    km, kr = _indici(mappa), _indici(prato_rifatto(zona, H))
    noto = (km >= 0) & (kr >= 0) & (kr >= km)
    if escludi is not None:
        noto &= ~escludi
    giu = np.where(noto, kr - km, 0)
    nuovo = gradini_netti(giu, noto)
    cambia = noto & (nuovo != giu)
    mappa[cambia] = RAMPA[np.clip(kr[cambia] - nuovo[cambia], 0, 4)]
    altri = scacchi_via(mappa)
    Image.fromarray(mappa.astype(np.uint8)).save(fm)
    print(zona, 'pixel del prato cambiati', int(cambia.sum()), '(su', int(noto.sum()), '); altre scacchiere:', altri)
    return cambia


if __name__ == '__main__':
    import strada_zone
    import strada_antica as sa
    for z in (sys.argv[1:] or ['comparsa', 'guida', 'pasto', 'albero', 'masso']):
        esc = None
        if z in strada_zone.ZONE:
            H = strada_zone.ZONE[z]['H']
            esc = rr._distanza(sa.impronta(strada_zone.ZONE[z]['nuova'], H, W), 3) <= 2
        pulisci(z, esc)
