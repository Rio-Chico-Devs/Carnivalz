"""Il cuore della palude, ricalcato dai tre disegni di Bru, in fila dopo le pozze: l'ingresso (il canale fra le due
rive alte), le pozze profonde dove attaccano le rane, la pozza della tartaruga gigante con la grotta in fondo (l'uscita,
che lei blocca).

Ogni disegno (1344x756) sta sulla scena 1280x720 con una scala sola (1280/1344). La mappa e' il disegno a toni piatti
come alle pozze: una tavolozza sola presa dai tre disegni (cosi' i bordi fra le scene tornano), i puntini isolati via.
Bru: "possiamo dare piu' definizione alla pixel art, in modo che sembri fatta da un umano?" ... "devi rimanere fedele
alla grafica data" ... "ancora troppi colori troppi pixel ... un lavoro molto piu' pulito vai con 32 colori": il
disegno e' ridotto a media d'area alla misura della scena (lavorarlo alla sua misura e poi campionarlo a punti
seghettava radici e bordi), bordi un poco rinforzati, un poco piu' di colore, appena appiattito (Kuwahara); poi 32
colori presi in Lab (gradini netti di luce e di tinta) piu' i pochi forti (il giallo dei fiori), via le macchie piu'
piccole di PULITO pixel e i bordi smussati. Serve scipy (pip install scipy) per le macchie.
Lei qui guada: si cammina nell'acqua bassa (dove si vede il fondo coi sassi), non nelle pozze profonde, non sulle rive
alte, sulle pareti di terra e sotto gli alberi. Dove si guada la pagina le nasconde i piedi e fa i cerchi nell'acqua
(<zona>_guado.png).

  /usr/bin/python3 -I strumenti/livelli/palude.py INGRESSO.jpg RANE.jpg TARTARUGA.jpg [cartella_anteprime]

Scrive art/livelli/<zona>.png, _pezzi.json, _passi.png, _prato.png, _fiori.json, _guado.png, .json. I disegni non vanno
nel repo.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import ruscello_radenna as rr     # noqa: E402
import pozze as pz                # noqa: E402

LIV = rr.LIV
W, H = 1280, 720
LUM = pz.LUM
COLORI = 32              # i colori presi dai disegni, piu' FORTI dai pixel piu' colorati
PULITO = 12              # le macchie di un colore piu' piccole di cosi' prendono il colore attorno
PESO_LAB = np.array([1.0, 1.4, 1.4])   # in Lab la tinta conta un poco piu' della luce
FORTI = 4
NOMI = ['palude_ingresso', 'palude_rane', 'palude_tartaruga']


def lab(rgb):
    """sRGB (0-255) in CIE Lab"""
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)



def kuwahara(a, r):
    """per ogni pixel la media del quadrante (r+1)x(r+1) attorno piu' uniforme"""
    L = a @ LUM
    h, w = L.shape
    k = r + 1
    def finestre(x):
        p = np.pad(x, [(k, k), (k, k)] + [(0, 0)] * (x.ndim - 2), mode='edge')
        c = np.pad(p.cumsum(0).cumsum(1), [(1, 0), (1, 0)] + [(0, 0)] * (x.ndim - 2))
        return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)
    mL, mL2, mC = finestre(L), finestre(L * L), finestre(a)
    var = mL2 - mL * mL
    meglio = np.full((h, w), np.inf); out = np.zeros_like(a)
    for oy in (1, k):
        for ox in (1, k):
            v = var[oy:oy + h, ox:ox + w]; c = mC[oy:oy + h, ox:ox + w]
            b = v < meglio
            meglio[b] = v[b]; out[b] = c[b]
    return out


def disegni(percorsi):
    """i disegni pronti al ricalco (float, alla misura della scena): media d'area, bordi un poco rinforzati, un poco
    piu' di colore, appena appiattiti"""
    ds = []
    for p in percorsi:
        im = Image.open(p).convert('RGB').resize((W, H), Image.BOX)
        a = np.asarray(im.filter(ImageFilter.UnsharpMask(radius=1, percent=60, threshold=1))).astype(float)
        m = a.mean(2, keepdims=True)
        ds.append(kuwahara(np.clip(m + (a - m) * 1.12, 0, 255), 1))
    return ds


def tavolozza(ds):
    rng = np.random.default_rng(7)
    campione = np.concatenate([d.reshape(-1, 3)[rng.choice(d.shape[0] * d.shape[1], 30000, replace=False)]
                               for d in ds])
    cl = lab(campione) * PESO_LAB
    k = pz.vicino(cl[:, None], pz.kmeans(cl, COLORI)).ravel()
    tav = np.array([campione[k == i].mean(0) for i in range(COLORI) if (k == i).any()])
    # i colori piccoli ma forti (il giallo dei fiori, i fiori rosa): dai pixel piu' colorati, lontani dalla tavolozza
    tutti = np.concatenate([d.reshape(-1, 3) for d in ds])
    sat = tutti.max(1) - tutti.min(1)
    forti = tutti[sat >= np.percentile(sat, 99.5)]
    lontani = forti[((forti[:, None, :] - tav[None]) ** 2).sum(-1).min(1) > 30 ** 2]
    if len(lontani) >= FORTI:
        tav = np.concatenate([tav, pz.kmeans(lontani[rng.choice(len(lontani), min(4000, len(lontani)),
                                                                replace=False)], FORTI)])
    return tav


def via_piccole(q, n, minimo):
    """le macchie (8-vicini) di un colore piu' piccole di 'minimo' prendono il colore piu' frequente attorno"""
    import scipy.ndimage as nd
    h, w = q.shape
    for _ in range(4):
        piccole = np.zeros((h, w), bool)
        for k in range(n):
            et, quante = nd.label(q == k, structure=np.ones((3, 3), int))
            if quante:
                piccole |= (np.bincount(et.ravel())[et] < minimo) & (et > 0)
        if not piccole.any():
            break
        v = pz._vicini(q, 1); ok = ~pz._vicini(piccole, 1)
        meglio = np.zeros((h, w), np.int32); conta = np.zeros((h, w), np.int32)
        for k in range(n):
            c = ((v == k) & ok).sum(-1); b = c > conta; meglio[b] = k; conta[b] = c[b]
        q = np.where(piccole & (conta > 0), meglio, q)
    return q


def ricalca(a, tav):
    """gli indici della tavolozza: il colore piu' vicino in Lab, via le macchie piccole, bordi smussati"""
    q = pz.vicino(lab(a) * PESO_LAB, lab(tav) * PESO_LAB).astype(np.int32)
    q = via_piccole(q, len(tav), PULITO)
    q = pz.moda(q, 3, 2)
    return via_piccole(q, len(tav), PULITO), a


def acqua_di(tav):
    """i colori dell'acqua (verde-azzurri)"""
    c = tav.astype(int)
    return (c[:, 2] - c[:, 0] >= 12) & (c[:, 2] >= c[:, 1] - 22)


def piu_grande(m):
    """il pezzo connesso piu' grande di m"""
    via = pz.pezzetti(m, int(m.sum() * 0.3) + 1)
    return m & ~via


def chiusi(m):
    """m piu' i buchi che chiude: i pezzi del resto che non toccano i lati destro e sinistro (in cima e in fondo il
    canale continua nelle altre scene, quindi la' non conta)"""
    from collections import deque
    fuori = np.zeros_like(m)
    q = deque()
    for y in range(H):
        for x in (0, W - 1):
            if not m[y, x] and not fuori[y, x]:
                fuori[y, x] = True; q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < H and 0 <= nx < W and not m[ny, nx] and not fuori[ny, nx]:
                fuori[ny, nx] = True; q.append((ny, nx))
    return ~fuori


def classi(q, a, tav, cima=None):
    """l'acqua (coi sassi sul fondo, le ninfee e i raggi di luce dentro), quella bassa dove si guada, gli ostacoli
    nell'acqua (le ninfee, le canne, i fiori, la schiuma attorno ai sassi che escono)"""
    grezza = acqua_di(tav)[q]
    acqua = pz.stringi(pz.gonfia(grezza, 2), 2)
    acqua = pz.gonfia(pz.stringi(acqua, 2), 2)
    acqua = piu_grande(acqua)
    # i raggi di luce chiari che scendono sull'acqua (in cima al canale): acqua anche loro
    c = tav.astype(int); lum = tav @ LUM
    raggi = (lum >= 95) & (np.abs(c[:, 0] - c[:, 1]) <= 16) & (c[:, 2] < c[:, 1]) & (c[:, 1] - c[:, 2] >= 8)
    acqua |= raggi[q] & pz.gonfia(acqua, 20)
    if cima:                                        # in cima il canale sotto i raggi, che toccano le rive
        x0, x1, y1 = cima
        acqua[:y1, x0:x1] = True
    acqua = chiusi(pz.stringi(pz.gonfia(acqua, 8), 8))
    acqua = piu_grande(acqua)
    # profonda: dove l'acqua attorno (25 px) e' scura
    L = Image.fromarray(np.clip(a @ LUM, 0, 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(12))
    bassa = acqua & (np.asarray(L).astype(float) >= PROFONDA)
    verde = (c[:, 1] - c[:, 0] >= 25) & (c[:, 1] - c[:, 2] >= 32) & (lum >= 60)     # le foglie, le canne
    bianco = pz.stringi(pz.gonfia((lum >= 175)[q], 2), 2)                         # i fiori, la schiuma
    bianco &= pz.pezzetti(bianco, 600)              # ma non i raggi di luce, lunghi
    ostacoli = acqua & (pz.stringi(pz.gonfia(verde[q], 2), 2) | bianco)
    ostacoli &= ~pz.pezzetti(ostacoli, 40)
    return acqua, bassa, ostacoli


PROFONDA = 55            # sotto questa luminosita' (media attorno) l'acqua e' una pozza profonda


def passi(acqua, bassa, ostacoli, aperti):
    """dove si cammina: l'acqua bassa, lontano dagli ostacoli e dalle rive (di lato un po' di piu': Lei e' larga)"""
    ok = bassa & ~pz.gonfia(ostacoli, 3)
    ok &= pz.stringi(bassa, 2)
    v = pz._vicini(acqua.astype(np.uint8), 0)[..., 0] > 0
    lato = np.ones_like(v)
    for d in range(1, 13):
        lato[:, d:] &= v[:, :-d]; lato[:, :-d] &= v[:, d:]
    ok &= lato
    ok[:, :22] = ok[:, -22:] = False
    ok[:60] = False
    for (x0, y0, x1, y1) in aperti:
        ok[y0:y1, x0:x1] = bassa[y0:y1, x0:x1] & ~pz.gonfia(ostacoli, 3)[y0:y1, x0:x1]
    return piu_grande(ok)


def salva(nome, out, ok, guado, pianta):
    rr._salva(out, os.path.join(LIV, nome + '.png'))
    m = np.zeros((H, W, 4), np.uint8); m[ok] = 255
    rr._salva(m, os.path.join(LIV, nome + '_passi.png'))
    m = np.zeros((H, W, 4), np.uint8); m[guado] = 255
    rr._salva(m, os.path.join(LIV, nome + '_guado.png'))
    rr._salva(np.zeros((H, W, 4), np.uint8), os.path.join(LIV, nome + '_prato.png'))
    nota = "Scritto da strumenti/livelli/palude.py: non toccare a mano."
    with open(os.path.join(LIV, nome + '_fiori.json'), 'w') as f:
        json.dump({"_nota": nota, "fiori": []}, f); f.write('\n')
    with open(os.path.join(LIV, nome + '_pezzi.json'), 'w') as f:
        json.dump({"_nota": nota, "pezzi": []}, f); f.write('\n')
    pianta = dict({"mappa": nome + ".png", "scala": 1, "pixel": 1, "ingrandimento": 2, "pezzi": nome + "_pezzi.json",
                   "passi": nome + "_passi.png", "prato": nome + "_prato.png", "fiori": nome + "_fiori.json",
                   "guado": nome + "_guado.png", "limiti": [0, 0, W, H]}, **pianta)
    with open(os.path.join(LIV, nome + '.json'), 'w') as f:
        json.dump(pianta, f, indent=1, ensure_ascii=False); f.write('\n')


# le scene: le aperture verso le altre (in fondo e in cima, dove passa il canale), dove si comincia, le stanze
SCENE = {
    'palude_ingresso': {
        'nome': "L'ingresso della palude", 'aperti': [(560, 650, 740, 720), (500, 0, 780, 80)],
        'cima': (522, 760, 70),
        'partenza': [650, 700],
        'stanze': [{"nome": "Dalle pozze", "rett": [500, 560, 800, 720]},
                   {"nome": "Il canale delle ninfee", "rett": [420, 0, 880, 560]},
                   {"nome": "L'ingresso della palude", "rett": [0, 0, W, H]}],
        'nota': "L'ingresso della palude, ricalcato dal disegno di Bru da strumenti/livelli/palude.py: il canale fra "
                "le rive alte coi grandi alberi, le pozze scure ai lati; Lei guada l'acqua bassa."},
    'palude_rane': {
        'nome': "Le pozze delle rane", 'aperti': [(560, 650, 740, 720), (480, 0, 800, 80)],
        'cima': (522, 760, 70),
        'partenza': [650, 700],
        'stanze': [{"nome": "Le pozze profonde", "rett": [240, 300, 1060, 640]},
                   {"nome": "Le pozze delle rane", "rett": [0, 0, W, H]}],
        'nota': "Le pozze profonde dove attaccano le rane, ricalcate dal disegno di Bru da strumenti/livelli/"
                "palude.py: l'acqua bassa coi sassi sul fondo fra le pozze scure."},
    'palude_tartaruga': {
        'nome': "La pozza della tartaruga", 'aperti': [(560, 650, 740, 720)],
        'partenza': [650, 700],
        'stanze': [{"nome": "La grotta", "rett": [540, 100, 760, 260]},
                   {"nome": "La pozza della tartaruga", "rett": [0, 0, W, H]}],
        'nota': "La pozza della tartaruga gigante, ricalcata dal disegno di Bru da strumenti/livelli/palude.py: in "
                "fondo la grotta, l'uscita, che la tartaruga blocca."},
}


def main(percorsi, anteprime=None):
    ds = disegni(percorsi)
    tav = tavolozza(ds)
    for n, d in zip(NOMI, ds):
        z = SCENE[n]
        q, a = ricalca(d, tav)
        acqua, bassa, ostacoli = classi(q, a, tav, z.get('cima'))
        ok = passi(acqua, bassa, ostacoli, z['aperti'])
        out = tav[q]
        salva(n, out, ok, pz.gonfia(acqua, 2), {"_nota": z['nota'], "nome": z['nome'], "partenza": z['partenza'],
                                                "verso": [0, -1], "stanze": z['stanze']})
        cima = np.nonzero(ok[60:80].any(0))[0]; fondo = np.nonzero(ok[H - 20:].any(0))[0]
        print(n, 'si cammina', int(ok.sum()), 'in cima x', cima.min() if len(cima) else '-',
              cima.max() if len(cima) else '-', 'in fondo x', fondo.min() if len(fondo) else '-',
              fondo.max() if len(fondo) else '-')
        if anteprime:
            v = out.copy(); v[~ok] = v[~ok] * 0.5 + np.array([120, 0, 0]) * 0.5
            Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).save(os.path.join(anteprime, n + '.png'))
            Image.fromarray(np.clip(np.rint(v), 0, 255).astype(np.uint8)).save(
                os.path.join(anteprime, n + '_passi.png'))


if __name__ == '__main__':
    main(sys.argv[1:4], sys.argv[4] if len(sys.argv) > 4 else None)
