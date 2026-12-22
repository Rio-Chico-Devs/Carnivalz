# L'apparizione di Lei. Bru (dicembre 2026): "all'inizio il terreno non e' warped, poi comincia a deformarsi e con un
# lampo che fa vibrare tutto lo schermo appare lei". Qui i fotogrammi del prato della comparsa mentre si torce; il
# lampo, il tremito e Lei li fa la pagina (strumenti/prova_corsa/modello.html, APPARE).
#
#   /usr/bin/python3 strumenti/livelli/apparizione.py [--zona casa_arrivo] [cartella_anteprime]   (un paio di minuti)
#
# La zona: la comparsa (le pianure, arrivo.py) o l'arrivo alla grande casa (casa.py): lo stesso prato torto, coi
# verdi e le ombre della sua zona. Dove la mappa non e' prato (la terrazza della casa) resta la mappa.
#
# Il prato torto della comparsa (arrivo.py) e' il prato di prato.py fatto sul campo delle macchie girato attorno al
# punto dove appare Lei (arrivo.disfa). Qui la torsione cresce da 0 a 1 (s): il campo delle macchie si gira di s, con
# le stesse soglie, e le foglioline, i ciuffi, le luci e gli accenti sono proprio quelli della mappa (presi mentre
# prato.py la rifa'), ognuno portato dove la sua macchia sta con la torsione s, dritto come dappertutto. Cosi' ogni
# fotogramma e' prato vero, a pixel, e a s = 1 e' la mappa pixel per pixel (lo controlla). Le ombre delle cose in piedi
# sono quelle della mappa: i gradini che la mappa ha in meno del prato rifatto, rimessi sopra a ogni fotogramma.
# Scrive art/livelli/comparsa_apparizione.png (i fotogrammi in fila, solo il riquadro che cambia) e la voce
# 'apparizione' in comparsa.json (da rifare se si rifa' arrivo.py).
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import arrivo as ar               # noqa: E402
import pasto_goblin as pg         # noqa: E402
import prato as _prato            # noqa: E402
import ruscello_radenna as rr     # noqa: E402

LIV = rr.LIV
ZONA = ar.ZONE['comparsa']
H, W = ZONA['H'], ar.W
C = ZONA['warp']
NOME = 'comparsa'
TAV, RAMPA, SCENDI = ar.PRATO, rr.PRATO_RAMPA, pg.scendi     # i verdi del prato, la sua rampa, le ombre


def imposta(nome):
    """la zona di cui fare i fotogrammi: i suoi dati, i suoi verdi e le sue ombre"""
    global ZONA, H, W, C, NOME, TAV, RAMPA, SCENDI
    NOME = nome
    if nome == 'comparsa':
        ZONA = ar.ZONE['comparsa']; H, W = ZONA['H'], ar.W
        TAV, RAMPA, SCENDI = ar.PRATO, rr.PRATO_RAMPA, pg.scendi
    else:
        import casa as cs                                    # noqa: E402
        ZONA = cs.ARRIVO; H, W = ZONA['H'], ZONA['W']
        TAV, RAMPA = cs.PRATO_CASA, cs.RAMPA_CASA
        SCENDI = lambda out, giu: cs._scendi(out, np.asarray(giu, int))     # noqa: E731
    C = ZONA['warp']
# i fotogrammi (Bru: "deve essere piu' fluido"): la torsione va da 0 a quasi tutta in DURATA secondi, piano
# all'inizio e sempre piu' in fretta (s = 0.96 (t / DURATA)^1.6), 30 al secondo; dove cambia di poco (all'inizio) un
# fotogramma resta su di piu'. Il primo e' il prato dritto; dopo l'ultimo il lampo, e sotto la mappa
DURATA, FPS, PASSO_MIN = 1.6, 30, 0.015
COLONNE = 6                       # l'atlante dei fotogrammi: 6 per riga


def orario():
    n = round(DURATA * FPS)
    ks, ultimo = [0], 0.0
    for k in range(1, n):
        s = 0.96 * (k / n) ** 1.6
        if s - ultimo >= PASSO_MIN:
            ks.append(k); ultimo = s
    return [0.96 * (k / n) ** 1.6 for k in ks], [round(k * 1000 / FPS) for k in ks]


S, TEMPI = orario()
N = len(S)


# oltre R0 la torsione va a gradi a quella intera, tutta da R1 in la' (li' sposta i fili d'erba di 3 pixel al piu'): i
# fotogrammi fuori dal cerchio sono gia' la mappa, e si tiene solo il riquadro di mezzo
R0, R1 = 290, 390


def s_di(r, s):
    """la torsione al raggio r per il fotogramma s"""
    t = np.clip((r - R0) / (R1 - R0), 0, 1)
    return s + (1 - s) * t * t * (3 - 2 * t)


def disfa(r, th, s):
    """arrivo.disfa con la torsione a s (a s = 1 e' la stessa, conto per conto)"""
    s = s_di(r, s)
    g = np.exp(-(r / ar.L_TORSIONE) ** 2)
    w = np.exp(-(r / ar.L_ONDE) ** 2)
    eps = w * sum((a * s) * np.sin(k * th + f) for a, k, f in ar.ONDE)
    return r * (1 + eps) * (1 + (ar.RISUCCHIO * s) * np.exp(-(r / ar.L_RISUCCHIO) ** 2)), th - (ar.TORSIONE * s) * g


def a_campo(x, y, s):
    """dove sta nel campo dritto il punto (x, y) del prato torto di s"""
    dx, dy = x - C[0], (y - C[1]) / ar.SQ
    rho, phi = disfa(np.hypot(dx, dy), np.arctan2(dy, dx), s)
    return C[0] + rho * np.cos(phi), C[1] + ar.SQ * rho * np.sin(phi)


def dal_campo(qx, qy, s):
    """il contrario: dove va a stare, nel prato torto di s, il punto (qx, qy) del campo dritto (il raggio si cerca a
    meta' e meta': cresce sempre col raggio di partenza)"""
    dx, dy = qx - C[0], (qy - C[1]) / ar.SQ
    rq, fq = np.hypot(dx, dy), np.arctan2(dy, dx)
    lo, hi = np.zeros_like(rq), rq / 0.85 + 1
    for _ in range(60):
        r = (lo + hi) / 2
        th = fq + (ar.TORSIONE * s_di(r, s)) * np.exp(-(r / ar.L_TORSIONE) ** 2)
        rho, _phi = disfa(r, th, s)
        su = rho < rq
        lo = np.where(su, r, lo); hi = np.where(su, hi, r)
    r = (lo + hi) / 2
    th = fq + (ar.TORSIONE * s_di(r, s)) * np.exp(-(r / ar.L_TORSIONE) ** 2)
    return C[0] + r * np.cos(th), C[1] + ar.SQ * r * np.sin(th)


def registra(dritto=False):
    """rifa' il prato della comparsa con prato.py e prende nota di ogni timbro (forma, posto, colore), delle pulizie e
    delle distanze (che dicono in che passo si e'); poi il campo dritto e le soglie"""
    log, campi = [], {}
    t0, p0, d0 = _prato.timbra, _prato.pulisci, _prato.distanza

    def timbra(img, forma, x0, y0, colore, dove=None):
        t0(img, forma, x0, y0, colore, dove)
        log.append(('T', forma, x0, y0, colore if isinstance(colore, dict) else tuple(int(v) for v in colore)))

    def pulisci(img):
        p0(img)
        log.append(('P',))

    def distanza(m, fino):
        log.append(('D',))
        return d0(m, fino)

    def deforma(F):
        campi['dritto'] = F.copy()
        campi['torto'] = F.copy() if dritto else ar.deforma_macchie(C)(F)
        return campi['torto']

    _prato.timbra, _prato.pulisci, _prato.distanza = timbra, pulisci, distanza
    try:
        p4, _ = _prato.prato(H, W, seme=ZONA['seme'], tav=TAV, fiori=[], deforma=deforma)
    finally:
        _prato.timbra, _prato.pulisci, _prato.distanza = t0, p0, d0
    scuro = 0.42
    t1, t2 = np.quantile(campi['torto'], [1 - scuro, 1 - scuro * 0.36])
    # i timbri per passo: dopo 2 distanze le foglie della macchia 1, dopo 4 quelle della 2, dopo 5 i ciuffi, dopo 6
    # le luci, dopo 8 gli accenti scurissimi (dopo la 7 ci sarebbero i fiori: in piedi, non sono nella mappa)
    passi = {'m1': [], 'm2': [], 'ciuffi': [], 'luci': [], 'accenti': []}
    nd = 0
    for e in log:
        if e[0] == 'D':
            nd += 1
        elif e[0] == 'T':
            passi[{2: 'm1', 4: 'm2', 5: 'ciuffi', 6: 'luci', 8: 'accenti'}[nd]].append(e[1:])
    return p4[3], campi['dritto'], (t1, t2), passi


def _ancore(timbri):
    w = np.array([len(t[0][0]) for t in timbri], float); h = np.array([len(t[0]) for t in timbri], float)
    return np.array([t[1] for t in timbri], float) + w / 2, np.array([t[2] for t in timbri], float) + h / 2, w, h


def sposta(timbri, s, da=1.0):
    """i timbri (forma, x0, y0, colore) portati da dove stanno nel prato girato di `da` (1: la mappa, 0: il prato
    dritto) a dove stanno con la torsione s: vanno con la loro macchia. Torna anche il raggio a cui finiscono"""
    if not timbri:
        return [], np.zeros(0)
    ax, ay, w, h = _ancore(timbri)
    qx, qy = a_campo(ax, ay, da) if da else (ax, ay)
    px, py = dal_campo(qx, qy, s)
    x0 = np.rint(px - w / 2).astype(int); y0 = np.rint(py - h / 2).astype(int)
    r = np.hypot(px - C[0], (py - C[1]) / ar.SQ)
    return [(t[0], int(x), int(y), t[3]) for t, x, y in zip(timbri, x0, y0)], r


def scelti(passi1, passi0, dadi, s):
    """i timbri del fotogramma s, gruppo per gruppo: quelli della mappa (che con la torsione piccola si fanno radi nel
    mezzo, dove il risucchio li allarga) e quelli del prato dritto vero (che con la torsione grande si stringono),
    ognuno col suo dado: della mappa quelli col dado sotto la torsione del posto, del dritto gli altri. A s = 1 tutti
    e soli quelli della mappa"""
    out = {}
    for g in passi1:
        t1, r1 = sposta(passi1[g], s, 1.0)
        t0, r0 = sposta(passi0[g], s, 0.0)
        u1, u0 = dadi[g]
        out[g] = [t for t, u, r in zip(t0, u0, r0) if u >= s_di(r, s)] + \
                 [t for t, u, r in zip(t1, u1, r1) if u < s_di(r, s)]
    return out


def prato_a(s, F0, soglie, passi):
    """passi: i timbri gia' scelti e messi al posto del fotogramma (scelti())"""
    """il prato della comparsa con la torsione s: le macchie dal campo girato di s, sopra gli stessi timbri spostati"""
    T = {k: np.array(v, np.uint8) for k, v in TAV.items()}
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    qx, qy = a_campo(xx, yy, s)
    F = ar._bilineare(F0, qx, qy)
    liv = (F >= soglie[0]).astype(int) + (F >= soglie[1]).astype(int)
    out = np.zeros((H, W, 3), np.uint8); out[:] = T['base']
    out[liv == 1] = T['medio']; out[liv == 2] = T['scuro']
    base, medio, scuro = (tuple(int(v) for v in T[k]) for k in ('base', 'medio', 'scuro'))
    # le foglie delle macchie: la maschera di ognuna dipende dalla macchia e dal colore (come in prato.py)
    m1 = {medio: liv <= 1, base: liv == 1, scuro: liv == 1}
    m2 = {scuro: None, medio: liv == 2}
    for forma, x0, y0, col in passi['m1']:
        _prato.timbra(out, forma, x0, y0, np.array(col, np.uint8), m1[col])
    for forma, x0, y0, col in passi['m2']:
        _prato.timbra(out, forma, x0, y0, np.array(col, np.uint8), m2[col])
    chiaro = (liv == 0) & (_prato.distanza(liv > 0, 3) > 3)
    for forma, x0, y0, col in passi['ciuffi']:
        _prato.timbra(out, forma, x0, y0, np.array(col, np.uint8), chiaro)
    _prato.pulisci(out)
    libero = np.all(out == T['base'], axis=-1)
    for forma, x0, y0, col in passi['luci']:
        _prato.timbra(out, forma, x0, y0, np.array(col, np.uint8), libero)
    cuore = (liv == 2) & (_prato.distanza(liv < 2, 6) > 4)
    for forma, x0, y0, col in passi['accenti']:
        _prato.timbra(out, forma, x0, y0, np.array(col, np.uint8), cuore)
    _prato.pulisci(out)
    return out


def gradini_ombra(G1, M, erba):
    """di quanti gradini della rampa del prato la mappa e' piu' scura del prato rifatto (le ombre delle cose in piedi);
    dove il prato era gia' in fondo alla rampa il gradino si prende dai vicini. Solo dove la mappa e' prato (erba)"""
    rampa = [tuple(int(v) for v in c) for c in RAMPA]
    idx = lambda a: np.select([np.all(a == np.array(c), -1) for c in rampa], list(range(len(rampa))), -1)
    i1, im = idx(G1), idx(M)
    assert (i1 >= 0).all() and (im[erba] >= 0).all(), 'colori fuori dalla rampa del prato'
    im = np.where(erba, im, i1)
    giu = np.clip(i1 - im, 0, None)
    ombra = giu > 0
    vicini = ndimage.maximum_filter(giu, size=3)
    # dove la mappa e' in fondo alla rampa l'ombra puo' essere stata di piu' (non c'era piu' dove scendere)
    buchi = ndimage.binary_fill_holes(ombra) & ~ombra & (i1 == 0)
    giu[buchi] = vicini[buchi]
    alza = ombra & (im == 0)
    giu[alza] = np.maximum(giu[alza], vicini[alza])
    return giu


def main(anteprime=None):
    M = np.asarray(Image.open(os.path.join(LIV, NOME + '.png')).convert('RGB'))
    # dove la mappa e' prato (nelle pianure: tutta); altrove (la terrazza della casa) i fotogrammi sono la mappa
    erba = np.zeros(M.shape[:2], bool)
    for c in RAMPA.astype(int):
        erba |= np.all(M == c, -1)
    if NOME == 'comparsa':
        erba[:] = True
    G1, F0, soglie, passi = registra()
    _G0, F00, _s0, passi0 = registra(dritto=True)
    assert (F00 == F0).all()
    print('timbri', {k: len(v) for k, v in passi.items()}, 'del dritto', {k: len(v) for k, v in passi0.items()})
    rng = np.random.default_rng(7)
    dadi = {g: (rng.random(len(passi[g])), rng.random(len(passi0[g]))) for g in passi}
    rifatto = prato_a(1.0, F0, soglie, scelti(passi, passi0, dadi, 1.0))
    assert (rifatto == G1).all(), 'il prato rifatto coi timbri non e\' quello di prato.py: %d pixel' % (rifatto != G1).any(2).sum()
    giu = gradini_ombra(G1, M, erba)
    rimesse = np.rint(SCENDI(G1.astype(float), giu)).astype(np.uint8)
    assert (rimesse[erba] == M[erba]).all(), 'le ombre rimesse non sono quelle della mappa'
    fot = []
    for s in S:
        f = np.rint(SCENDI(prato_a(s, F0, soglie, scelti(passi, passi0, dadi, s)).astype(float), giu)).astype(np.uint8)
        f[~erba] = M[~erba]
        fot.append(f)
        print('s %.3f: diverso dalla mappa in %d pixel' % (s, (f != M).any(2).sum()))
    diverso = np.zeros((H, W), bool)
    for f in fot:
        diverso |= (f != M).any(2)
    ys, xs = np.nonzero(diverso)
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    w, h = x1 - x0, y1 - y0
    righe = -(-N // COLONNE)
    atl = np.zeros((h * righe, w * COLONNE, 3), np.uint8)
    for k, f in enumerate(fot):
        r, c = divmod(k, COLONNE)
        atl[r * h:(r + 1) * h, c * w:(c + 1) * w] = f[y0:y1, x0:x1]
    # webp senza perdite: un terzo piu' leggero del png; riletto uguale pixel per pixel
    nome = NOME + '_apparizione.webp'
    Image.fromarray(atl).save(os.path.join(LIV, nome), 'WEBP', lossless=True, quality=100, method=6)
    assert (np.asarray(Image.open(os.path.join(LIV, nome)).convert('RGB')) == atl).all()
    colori = np.unique(atl.reshape(-1, 3), axis=0)
    pj = os.path.join(LIV, NOME + '.json')
    with open(pj, encoding='utf-8') as fh:
        pianta = json.load(fh)
    pianta['apparizione'] = {
        "_nota": "Scritto da strumenti/livelli/apparizione.py: il prato mentre si torce (s = torsione, 1 = la mappa), "
                 "solo il riquadro [x, y, w, h] che cambia; i fotogrammi in un atlante di `colonne` per riga, ognuno "
                 "dal tempo t (ms dall'inizio della torsione), fino a `durata` (poi il lampo).",
        "file": nome, "n": N, "rett": [x0, y0, w, h], "colonne": COLONNE, "t": TEMPI, "durata": round(DURATA * 1000),
        "s": [round(v, 3) for v in S], "centro": list(C)}
    with open(pj, 'w', encoding='utf-8') as fh:
        json.dump(pianta, fh, indent=1, ensure_ascii=False)
        fh.write('\n')
    print('riquadro', x0, y0, w, h, 'colori', len(colori), 'file', os.path.getsize(os.path.join(LIV, nome)) // 1024, 'KB')
    if anteprime:
        os.makedirs(anteprime, exist_ok=True)
        for k, f in enumerate(fot + [M]):
            Image.fromarray(f).save(os.path.join(anteprime, 'f%02d.png' % k))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--zona']:
        imposta(a[1]); a = a[2:]
    main(a[0] if a else None)
