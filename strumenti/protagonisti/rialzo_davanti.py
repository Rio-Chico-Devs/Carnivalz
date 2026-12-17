"""Lei si rialza dopo l'apparizione (Bru, disegni 16 e 17: "quando arriva possiamo fare che appare cosi'? poi si
rialza, cerca di completare i frame"). Le pose chiave sono i disegni portati alla scala di Lei (non nel repo):
rialzo_a_terra.png (la 1, dallo zoom 17: a terra stordita, occhi a spirale, il ghirigoro e le stelline sopra),
rialzo_carponi.png (la 2), rialzo_in_ginocchio.png (la 3, il guanto sulla testa, la goccia, i segni del tremito) e
in piedi davanti_ferma.png (la 4). In mezzo: a terra gli occhi girano, le stelline brillano e il ghirigoro galleggia;
carponi la testa ondeggia; in ginocchio trema coi segni che lampeggiano; per passare da una posa all'altra un
fotogramma schiacciato (2 righe in meno, il corpo piu' basso), per alzarsi due accosciati. L'ultimo fotogramma e'
il primo dell'attesa (davanti_attesa), cosi' si attacca senza salti.
Tela 64x76 come l'attesa (2 righe libere sopra), suole alla riga 74, Lei in piedi a x 12-51.
uso: rialzo_davanti.py   (scrive lei_chibi/davanti_rialzo.png e le durate in lei_chibi/corsa.json)"""
import json
import os

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
LEI = os.path.join(QUI, 'lei_chibi')
W, H, SUOLO = 64, 76, 74


def carica(nome):
    return np.asarray(Image.open(os.path.join(LEI, nome)).convert('RGBA')).copy()


def taglia(a):
    ys, xs = np.nonzero(a[..., 3])
    return a[:ys.max() + 1]


def tela(a, x):
    """la posa sulla tela, con l'ultima riga piena sulle suole e il bordo sinistro a x"""
    a = taglia(a)
    t = np.zeros((H, W, 4), np.uint8)
    h, w = a.shape[:2]
    y = SUOLO - h + 1
    t[max(y, 0):y + h, x:x + w] = a[max(-y, 0):]
    return t


def via_righe(a, righe):
    """toglie le righe date: quello che sta sopra scende, i piedi restano"""
    tenute = [r for r in range(a.shape[0]) if r not in righe]
    b = np.zeros_like(a)
    b[a.shape[0] - len(tenute):] = a[tenute]
    return b


def sposta(a, y0, y1, dx):
    """sposta di dx le righe y0..y1-1 (la testa che ondeggia)"""
    b = a.copy()
    b[y0:y1] = 0
    if dx >= 0: b[y0:y1, dx:] = a[y0:y1, :a.shape[1] - dx]
    else: b[y0:y1, :dx] = a[y0:y1, -dx:]
    return b


def centro(a):
    ys, xs = np.nonzero(a[..., 3])
    return xs.mean()


PELLE = (185, 145, 108)
NERO = (6, 7, 15)
LILLA = (148, 136, 190)
BIANCO = (228, 215, 241)
TONI_PELLE = {(127, 86, 89), (160, 114, 107), (185, 145, 108), (203, 164, 138), (205, 120, 118)}   # m p r u R


def gira_spirale(a, x0, y0, k, w=5, h=5):
    """la spirale dell'occhio (i pixel scuri del riquadro w x h) girata di k quarti in senso orario attorno al suo
    centro; dove non c'e' piu' resta la pelle che ha intorno (il tono piu' presente fra i vicini: l'ombra sotto la
    frangia resta ombra)"""
    b = a.copy()
    q = a[y0:y0 + h, x0:x0 + w]
    scuro = (q[..., :3].astype(int).sum(2) < 200) & (q[..., 3] > 0)
    ys, xs = np.nonzero(scuro)
    sub = scuro[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    g = np.rot90(sub, -k)
    cx, cy = x0 + (xs.min() + xs.max()) / 2, y0 + (ys.min() + ys.max()) / 2
    gx, gy = int(round(cx - (g.shape[1] - 1) / 2)), int(round(cy - (g.shape[0] - 1) / 2))
    spirale = {(y0 + y, x0 + x) for y, x in zip(ys, xs)}
    for y, x in spirale:
        voti = {}
        for r in (1, 2):
            for yy in range(y - r, y + r + 1):
                for xx in range(x - r, x + r + 1):
                    if max(abs(yy - y), abs(xx - x)) != r or (yy, xx) in spirale: continue
                    if 0 <= yy < a.shape[0] and 0 <= xx < a.shape[1] and a[yy, xx, 3]:
                        c = tuple(int(v) for v in a[yy, xx, :3])
                        if c in TONI_PELLE: voti[c] = voti.get(c, 0) + 1
            if voti: break
        b[y, x, :3] = max(voti, key=voti.get) if voti else PELLE
    for j, i in zip(*np.nonzero(g)): b[gy + j, gx + i, :3] = NERO; b[gy + j, gx + i, 3] = 255
    return b


def stellina(a, x, y, forma, centro_col):
    """forma: 'croce' (4 bracci lilla e il centro), 'rombo' (4 punti lilla, vuoto in mezzo), 'punto', None"""
    for (dx, dy) in ((0, -1), (-1, 0), (1, 0), (0, 1), (0, 0)):
        a[y + dy, x + dx] = 0
    if forma in ('croce', 'rombo'):
        for (dx, dy) in ((0, -1), (-1, 0), (1, 0), (0, 1)):
            a[y + dy, x + dx, :3] = LILLA; a[y + dy, x + dx, 3] = 255
    if forma in ('croce', 'punto'):
        a[y, x, :3] = centro_col; a[y, x, 3] = 255


def a_terra(k1, f):
    """f 0-3: gli occhi girano di un quarto a fotogramma, le stelline brillano a turno, il ghirigoro galleggia"""
    a = gira_spirale(k1, 29, 19, f)
    a = gira_spirale(a, 20, 23, f, 5, 6)     # Bru l'ha ridisegnata 5x6
    giro = [0, -1, -1, 0][f]
    if giro:
        r = a[2:10, 32:41].copy()
        a[1:10, 32:41] = 0
        a[2 + giro:10 + giro, 32:41] = r
    stellina(a, 28, 2, ['croce', 'punto', None, 'punto'][f], BIANCO)
    stellina(a, 39, 11, ['punto', 'rombo', 'punto', None][f], LILLA)
    return a


def segni(a, accesi):
    """i segni del tremito in ginocchio (x 1 righe 21-23, x 40 righe 13-15)"""
    b = a.copy()
    if not accesi:
        b[21:24, 1] = 0
        b[13:16, 40] = 0
    return b


def main():
    k1, k2, k3 = (carica('rialzo_a_terra.png'), carica('rialzo_carponi.png'), carica('rialzo_in_ginocchio.png'))
    k4 = carica('davanti_ferma.png')
    c4 = 12 + centro(k4)
    x1, x2, x3 = (int(round(c4 - centro(taglia(k)))) for k in (k1, k2, k3))
    fot, dur = [], []

    def metti(a, x, ms):
        fot.append(tela(a, x)); dur.append(ms)

    for giro in range(3):                       # a terra, stordita (sotto il lampo e lo scossone)
        for f in range(4): metti(a_terra(k1, f), x1, 120)
    def carponi(f):                             # Bru: "anche nel rialzo dovrebbero girare le spirali"
        return gira_spirale(gira_spirale(k2, 9, 32, f), 21, 31, f)
    metti(via_righe(carponi(0), (46, 47)), x2, 90)      # carponi: prima schiacciata
    for f, dx in enumerate((0, 1, 0, -1)): metti(sposta(carponi(f + 1), 0, 41, dx), x2, 110)
    metti(via_righe(k3, (46, 47)), x3, 90)      # in ginocchio: prima schiacciata
    for f, dx in enumerate((0, 1, 0, -1)): metti(segni(sposta(k3, 0, 44, dx), f % 2 == 0), x3, 120)
    metti(via_righe(k4, (49, 50, 59, 60)), 12, 90)   # si alza: accosciata, poi meno, poi in piedi
    metti(via_righe(k4, (59, 60)), 12, 80)
    metti(k4, 12, 120)
    foglio = np.concatenate(fot, axis=1)
    Image.fromarray(foglio).save(os.path.join(LEI, 'davanti_rialzo.png'))
    p = os.path.join(LEI, 'corsa.json')
    c = json.load(open(p))
    c['durate_ms']['davanti_rialzo'] = dur
    c['_rialzo'] = ("Lei si rialza dopo l'apparizione, dai disegni 16 e 17 di Bru (davanti_rialzo.png, %d fotogrammi "
                    "64x76, suole alla riga 74, in piedi a x 12-51 come l'attesa): a terra stordita (rialzo_a_terra, "
                    "gli occhi a spirale girano, le stelline brillano, il ghirigoro galleggia), carponi "
                    "(rialzo_carponi, la testa ondeggia e le spirali girano ancora), in ginocchio col guanto sulla testa (rialzo_in_ginocchio, "
                    "trema e i segni lampeggiano), accosciata e in piedi (l'ultimo e' il primo dell'attesa). Fatta "
                    "da strumenti/protagonisti/rialzo_davanti.py." % len(fot))
    json.dump(c, open(p, 'w'), ensure_ascii=False, indent=2)
    open(p, 'a').write('\n')
    print('fotogrammi', len(fot), 'durata', sum(dur), 'ms', 'x', x1, x2, x3, 12)


if __name__ == '__main__':
    main()
