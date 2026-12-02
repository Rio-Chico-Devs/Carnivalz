"""La strada antica (strada_antica.py) posata nelle zone gia' fatte (masso, albero, pasto), al posto della strada
stretta di prima, senza rifare le mappe (Bru, immagine 139: "far finta di essere stati dei posatori di strade"; "si
segue una logica quadrata"). Il ruscello invece la fa il suo costruttore (ruscello_radenna.py, col ponte largo).

Per ogni zona: il tracciato nuovo, tratti dritti verticali e orizzontali, alla stessa colonna della zona accanto sui
bordi; dentro il corridoio (la strada vecchia piu' la nuova) il prato rifatto col seme della zona (viene identico a
quello della mappa) e le sue ombre (quante volte la mappa e' piu' scura del prato rifatto, lette attorno e portate
dentro, lontano dai bordi della strada vecchia che avevano la loro ombrina; ombre piene, senza scacchiera: Bru);
sopra, la strada nuova, scurita dalle stesse ombre. Fuori dal corridoio e sulle cose che
non sono ne' prato ne' strada (la piazza del pasto, le scie) niente cambia. Poi la maschera dell'erba (dove saltano i
fili ai passi e scintilla il vento) e i fiori in piedi (via quelli sulla pietra).
Va fatto sulle mappe uscite dai costruttori (scene_pianure.py, pasto_goblin.py), che hanno ancora la strada vecchia.

  python3 strumenti/livelli/strada_zone.py [zona ...]
"""
import json
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import prato as _prato             # noqa: E402
import ruscello_radenna as rr      # noqa: E402
import pasto_goblin as pg          # noqa: E402
import scene_pianure as sp         # noqa: E402
import strada_antica as sa         # noqa: E402

LIV = os.path.join(QUI, '..', '..', 'art', 'livelli')
W = 1280
RAMPA = [tuple(_prato.TINTE['A'][k]) for k in ('profondo', 'scuro', 'medio', 'base', 'luce')]
FIORELLINI = [tuple(_prato.TINTE['A'][k]) for k in ('petalo', 'cuore')]
PIETRA = [tuple(int(v) for v in c) for c in rr.P_NUOVA]

# le zone una sopra l'altra: pasto, ruscello, albero, masso. La strada e' fatta solo di tratti dritti (verticali e
# orizzontali, angoli retti: Bru). Ai bordi ha la stessa colonna di qua e di la' (640 fra pasto, ruscello e albero; 503
# fra albero e masso), e la riga del motivo continua: 'riga_cima' e' la riga del motivo sulla prima riga della mappa
# (pasto 25; ogni zona alta 720 sopra un'altra: +5)
ZONE = {
    # dall'albero (in basso) a nord verso il bivio: dritta a x 503 (prima girava larga fino a x 566); la scia verso la
    # scaletta ora parte dal bordo della strada nuova
    'masso': dict(H=720, seme_prato=113, seme=13, riga_cima=40,
                  vecchia=[(503.5, 760), (503.5, 700), (512, 610), (536, 520), (560, 430), (566, 340), (552, 250),
                           (530, 160), (514, 80), (510, 0), (510, -40)],
                  nuova=[(503, 760), (503, -40)],
                  scie=[([(552, 470), (600, 488), (650, 488), (688, 476)], 9)],
                  scie_nuove=[([(530, 464), (552, 470), (600, 488)], 9)]),
    # dal ponte (in basso, x 640) sale dritta, poi gira ad angolo retto verso sinistra e risale dritta fino al masso
    'albero': dict(H=720, seme_prato=97, seme=7, riga_cima=35,
                   vecchia=[(613.5, 760), (613.5, 700), (604, 600), (580, 480), (552, 360), (528, 240), (510, 120),
                            (504, 0), (503, -40)],
                   nuova=[(640, 760), (640, 340), (503, 340), (503, -40)]),
    # dalla piazza antica (il goblin) dritta a nord verso il ruscello
    'pasto': dict(H=800, seme_prato=58, seme=5, riga_cima=25, piazza=pg.PIAZZA_C,
                  vecchia=pg.STRADA, nuova=[(640, 330), (640, -40)]),
}


def _indici(img, colori):
    """per ogni pixel l'indice del colore in 'colori' (-1 se non c'e')"""
    k = np.full(img.shape[:2], -1)
    for i, c in enumerate(colori):
        k[np.all(img == np.array(c), -1)] = i
    return k


def _ombre(mappa, prato, fonte, raggio=60):
    """i gradini d'ombra: dove la mappa e' prato, quanti gradini sotto il prato rifatto; portati dentro i buchi
    (fuori da 'fonte') dai vicini, allargandosi"""
    km, kp = _indici(mappa, RAMPA), _indici(prato, RAMPA)
    ok = fonte & (km >= 0) & (kp >= 0)
    giu = np.where(ok, np.clip(kp - km, 0, 3), 0).astype(float)
    H, W = ok.shape

    def _box(m):
        q = np.pad(m, 1)
        return sum(q[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] for dy in (-1, 0, 1) for dx in (-1, 0, 1))
    # lette un po' sfumate (se ci fosse ancora una scacchiera diventa mezzo gradino), poi piene: niente pixel si' e no
    sp = _box(ok.astype(float))
    g = np.where(sp > 0, _box(giu * ok) / np.maximum(sp, 1e-9), 0.0)
    p = (sp > 0).astype(float)
    for _ in range(raggio):
        if (p > 0).all():
            break
        gp = np.pad(g, 1); pp = np.pad(p, 1)
        sg = gp[:-2, 1:-1] + gp[2:, 1:-1] + gp[1:-1, :-2] + gp[1:-1, 2:]
        sp = pp[:-2, 1:-1] + pp[2:, 1:-1] + pp[1:-1, :-2] + pp[1:-1, 2:]
        nuovi = (p == 0) & (sp > 0)
        g = np.where(nuovi, sg / np.maximum(sp, 1e-9), g)
        p = np.where(nuovi, 1.0, p)
        g = np.where(p > 0, g, 0)
    giu = np.where(ok, giu, np.floor(g + 0.5))
    return giu.astype(int)


def corridoio(nome, mappa):
    """dove posa() rifa' tutto: la strada vecchia e la nuova, sul prato e sulla pietra (non la piazza del pasto)"""
    return _corridoio(ZONE[nome], mappa)[0]


def _corridoio(z, mappa):
    H = z['H']
    lin_v, u_v = rr.curva(z['vecchia'])
    Dv, _, _ = rr.campo(lin_v, u_v, 24, H, 0)
    Dn = rr._distanza(sa.impronta(z['nuova'], H, W), 8).astype(float)
    tocca = (_indici(mappa, RAMPA + FIORELLINI) >= 0) | (_indici(mappa, PIETRA) >= 0)
    if 'piazza' in z:
        a = np.asarray(Image.open(os.path.join(LIV, 'terreni', 'piazza_radenna_tavolozza.png')).convert('RGBA'))
        piena = np.zeros(a.shape[:2], bool)
        for y, x in pg._pezzi(a[..., 3] > 0)[0]:
            piena[y, x] = True
        ph, pw = piena.shape
        x0, y0 = z['piazza'][0] - pw // 2, z['piazza'][1] - ph // 2
        lastra = np.zeros((H, W), bool)
        lastra[y0:y0 + ph, x0:x0 + pw] = piena
        tocca &= ~rr._chiudi(lastra, 6)
    return ((Dv < 17.5) | (Dn <= 1)) & tocca, Dv, Dn


def posa(nome, giu=None):
    """giu: i gradini d'ombra da usare (le ombre delle cose, ombre_cose.py); se manca si leggono dalla mappa attorno"""
    z = ZONE[nome]
    H = z['H']
    mappa = np.asarray(Image.open(os.path.join(LIV, nome + '.png')).convert('RGB')).astype(int)
    p4, _ = _prato.prato(H, W, seme=z['seme_prato'], tav=_prato.TINTE['A'], fiori=[])
    prato = p4[3].astype(int)
    # dove si rifa' tutto: la strada vecchia e la nuova (Dn: quanti passi dalla strada nuova), sul prato (coi
    # fiorellini) e sulla pietra della strada; non la piazza del pasto (le sue lastre con le fughe)
    corridoio, Dv, Dn = _corridoio(z, mappa)
    if giu is None:
        # le ombre: lette fuori dal corridoio, lontano dalla strada vecchia (che aveva la sua ombrina ai bordi) e
        # dalle scie (l'erba pestata non e' ombra)
        fonte = (Dv > 19) & (Dn > 2)
        for punti, largo in z.get('scie', []) + z.get('scie_nuove', []):
            ls, us = rr.curva(punti)
            Ds, _, _ = rr.campo(ls, us, largo + 8, H, 0)
            fonte &= ~(Ds < largo / 2.0 + 6)
        giu = _ombre(mappa, prato, fonte)
    fondo = prato.copy()
    kp = _indici(prato, RAMPA)
    sc = kp >= 0
    fondo[sc] = np.array(RAMPA)[np.clip(kp[sc] - giu[sc], 0, 4)]
    # le scie che arrivano alla strada nuova (erba pestata e qualche chiazza di terra, come in scene_pianure)
    rng = np.random.default_rng(z['seme'] + 100)
    for punti, largo in z.get('scie_nuove', []):
        pestata, terra = sp.sentiero(H, punti, largo, rng, tenue=True)
        pg.scendi(fondo, (pestata & corridoio).astype(int))
        fondo[terra & corridoio] = sp.TERRA[2]
    col, pietra, impronta = sa.strada(fondo, z['nuova'], seme=z['seme'], riga_cima=z['riga_cima'], giu=giu)
    nuova = mappa.copy()
    nuova[corridoio] = np.rint(col[corridoio]).astype(int)
    Image.fromarray(np.clip(nuova, 0, 255).astype(np.uint8)).save(os.path.join(LIV, nome + '.png'))
    # la maschera dell'erba: nel corridoio e' erba dove non c'e' pietra
    pianta = json.load(open(os.path.join(LIV, nome + '.json'), encoding='utf-8'))
    fp = os.path.join(LIV, pianta['prato'])
    pr = np.asarray(Image.open(fp).convert('RGBA')).copy()
    erba = (_indici(nuova, RAMPA) >= 0) & ~pietra
    pr[corridoio] = 0
    pr[corridoio & erba] = 255
    Image.fromarray(pr).save(fp)
    # i fiori in piedi: via quelli sulla pietra nuova
    ff = os.path.join(LIV, pianta['fiori'])
    fj = json.load(open(ff, encoding='utf-8'))
    prima = len(fj['fiori'])
    fj['fiori'] = [f for f in fj['fiori'] if not (0 <= f[1] < H and 0 <= f[0] < W and
                                                   (pietra[f[1], f[0]] or corridoio[f[1], f[0]] and not erba[f[1], f[0]]))]
    with open(ff, 'w', encoding='utf-8') as f:
        json.dump(fj, f, ensure_ascii=False)
        f.write('\n')
    # le cose in piedi sulla strada nuova (da spostare)
    sopra = []
    for p in json.load(open(os.path.join(LIV, pianta['pezzi']), encoding='utf-8'))['pezzi']:
        x, y = int(p[1]), int(p[2])
        if 0 <= y < H and 0 <= x < W and Dn[y, x] <= 4:
            sopra.append(p[0].split('/')[-1] + ' %d,%d' % (x, y))
    print(nome, 'corridoio', int(corridoio.sum()), 'px; fiori', prima, '->', len(fj['fiori']),
          '; cose sulla strada:', sopra or 'nessuna')


if __name__ == '__main__':
    for n in (sys.argv[1:] or list(ZONE)):
        posa(n)
