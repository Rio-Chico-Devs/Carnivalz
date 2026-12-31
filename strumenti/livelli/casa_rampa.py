"""La grande casa, di sopra (dicembre 2026; Bru: "nella stanza con le 3 porte fai una rampa di scala come quella in foto ma
non con lo stesso pavimento, usiamo il nostro"): casa_piano_sopra dal suo disegno (non nel repo), alla stessa misura.

  /usr/bin/python3 -I strumenti/livelli/casa_rampa.py RAMPA.jpg [cartella_prove]      30 s
  /usr/bin/python3 -I strumenti/livelli/casa_rampa.py --passi [cartella_prove]        pezzi, passi e json dalla mappa scritta

Poi casa_stanze.py (le uscite) e notte.py --zona casa_piano_sopra. La porta nascosta sotto la balconata (NASCOSTA) fa vedere la
cabina dell'ascensore: casa_ascensore.png di casa_stanze.py deve gia' esserci.

Dal disegno: la scala, il pianerottolo, le due balconate, le pareti. Nostri: il parquet, i muri attorno (dritti, col disegno
della parete), le porte, i lampadari. Le due meta' passano dallo stesso codice, la destra specchiata e poi rimessa dritta:
i pixel restano quelli del disegno, da una parte e dall'altra."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_interni as ci    # noqa: E402
import casa_scale as cs      # noqa: E402
import casa_stanze as st     # noqa: E402

ZONA = 'casa_piano_sopra'
PARTI = 'pezzi/casa/interni/parti/'
W, H = 1344, 768
META = W // 2
DY = 4                            # le righe del disegno scendono di 4: sopra, la parete e' alta un motivo (37 righe) in piu'
TERRA = 318                       # la riga dove la parete di sotto tocca il pavimento
FRONTE = 415                      # il punto a terra sotto il bordo delle balconate
SINISTRA = DESTRA = 520           # fin dove sono aperti i lati, sotto le balconate
PORTA = ('porta_arco', 124)       # la porta di ogni balconata: il pezzo, la distanza del suo mezzo dal lato
PASSATOIA = 176                   # quanto e' lunga la passatoia ai piedi della scala
LUNGO = 380                       # la catena dei lampadari arriva al soffitto
LAMPADARIO = (300, 376)           # il mezzo (dal lato) e la riga piu' bassa


def ripeti(R, righe, da, passo, x0, x1, fase=None):
    """le colonne x0..x1 riempite ripetendo R[righe, da:da+passo], in fase con le colonne del disegno"""
    x = np.arange(x0, x1)
    return R[righe[0]:righe[1], da + (x - (da if fase is None else fase)) % passo]


def scala_davanti(R):
    """dove sta la scala di mezzo sotto la riga del pavimento (meta' sinistra, righe del disegno): dal corrimano in la'"""
    m = np.zeros((756, META), bool)
    bordo = [(300, 598), (326, 597), (337, 596), (346, 595), (357, 594), (366, 593), (375, 592), (383, 591), (394, 590),
             (400, 588), (402, 585), (404, 584), (406, 583), (412, 584), (414, 583), (416, 581), (425, 581), (426, 582),
             (433, 582), (434, 583), (466, 583), (467, 581), (486, 581)]
    for (y0, x), (y1, _) in zip(bordo, bordo[1:] + [(486, 0)]):
        m[y0:y1, x:] = True
    m[480:486, 604:] = False                      # fra i due pilastri l'ultimo gradino finisce prima
    return m


def meta(R, el):
    """la meta' sinistra della stanza: la mappa e la maschera di quello che sta davanti a chi cammina di sopra"""
    M = np.zeros((H, META, 3), np.uint8)
    # la parete: la cornice, il damasco (un motivo in piu' in altezza), il pilastro
    M[0:24] = ripeti(R, (33, 57), 557, 228, 0, META)
    dam = np.concatenate([R[57:131], R[94:148]])                       # 128 righe, i motivi combaciano
    M[24:152] = ripeti(dam, (0, 128), 557, 228, 0, META)
    M[0:24, 508:540] = R[33:57, 508:540]
    fusto = np.concatenate([R[57:94], R[70:94], R[70:83]])             # il capitello, poi il fusto (righe tutte uguali)
    M[24:98, 509:538] = fusto[:, 509:538]
    # il mezzo: la ringhiera dietro, il pianerottolo, le rampe di lato, la scala
    M[98:98 + 756 - 94, 508:][:H - 98] = R[94:756, 508:META][:H - 98]
    M[98:104, 540:572] = ripeti(dam, (74, 80), 557, 228, 540, 572)
    # la balconata. Dietro: la ringhiera contro la parete, il listello, il tappeto col bordo d'oro
    riga = lambda y: y + DY                                            # noqa: E731
    M[riga(98):riga(145), 0:374] = ripeti(R, (98, 145), 374, 119, 0, 374)
    M[riga(98):riga(145), 374:508] = R[98:145, 374:508]
    F = R[145:195].copy()
    F[:, 360:376] = R[145:195, 344:360]                                # via la catena del lampadario
    F[:, 54:264] = F[:, 264:474][:, ::-1]                              # verso il muro continua specchiato: nessuna cucitura
    M[riga(145):riga(195), 0:508] = F[:, 0:508]
    # davanti: la ringhiera e la trave
    G = R[195:261].copy()
    G[:, 358:376] = R[195:261, 374:392]
    G[:, 0:198] = G[:, 144:342]
    M[riga(195):riga(261), 54:508] = G[:, 54:508]
    M[riga(242):riga(261), 0:54] = R[242:261, 216:270]
    # sotto: la parete in ombra
    M[riga(261):TERRA, 0:489] = ripeti(R, (261, TERRA - DY), 430, 59, 0, 489)
    M[riga(261):TERRA, 489:508] = R[261:TERRA - DY, 489:508]
    return M


def passatoia(R):
    """la passatoia ai piedi della scala (meta' sinistra, dalla riga 480 del disegno): nel disegno si allarga verso di noi,
    qui corre dritta: ogni riga scivola di pixel interi, il bordo di fuori e quello di dentro ognuno col suo pendio"""
    y = np.arange(PASSATOIA)
    fuori, dentro = np.round(0.0489 * y).astype(int), np.round(0.034 * y).astype(int)
    out = np.zeros((PASSATOIA, META - 615, 3), np.uint8)
    for k in y:
        out[k, :9] = R[480 + k, 615 - fuori[k]:624 - fuori[k]]
        out[k, 9:] = R[480 + k, 624 - dentro[k]:META - dentro[k]]
    return out


def strappata(P, el):
    """il capo della passatoia finisce strappato come quella dell'atrio: lo stesso orlo, un filo scuro e uno d'ombra"""
    n, w = P.shape[:2]
    orlo = np.zeros(w, int)
    for nome, su in (('passatoia', False), ('passatoia_2', True)):      # gli strappi di due capi, uno sull'altro
        a = ci._carica(el, nome)[..., 3] > 127
        a = a if su else a[::-1]
        o = np.array([np.nonzero(a[:, x])[0].min() for x in range(2, a.shape[1] - 2)])
        orlo += (o - o.min())[np.arange(w) * len(o) // w]
    orlo = np.minimum(orlo * 2, 44)
    m = np.arange(n)[:, None] < n - orlo[None]
    scuro, ombra = P[0:1, 0], (P[..., 2].astype(int) > P[..., 1].astype(int) + 6)
    toni = np.unique(P[ombra], axis=0)
    toni = toni[np.argsort(toni @ np.array([.3, .59, .11]))]
    for x in range(w):
        y = n - 1 - orlo[x]
        if P[y - 1, x, 2] > P[y - 1, x, 1] + 6:
            P[y - 1, x] = toni[len(toni) // 3]
        P[y, x] = scuro
    return m


def lume(a):
    return a.astype(float) @ np.array([.3, .59, .11])


def davanti(M):
    """la balconata, il corrimano di lato e la trave (meta' sinistra, righe della mappa): quello che copre chi passa dietro o
    sotto. Fra i balaustri si vede dietro: i vuoti sono le macchie chiare chiuse dai contorni scuri"""
    q = lambda f: [(x, y + DY) for x, y in f]                          # noqa: E731
    m = np.zeros((H, META), bool)
    m[246:265, 0:490] = True                                           # la trave, anche sopra il passaggio
    m[198:246, 54:490] = True                                          # la ringhiera
    m |= cs.poligono([q([(489, 187), (508, 187), (508, 196), (597, 258), (596, 253), (616, 253), (616, 268), (613, 272),
                         (613, 312), (598, 327), (508, 266), (489, 266)])], H, META)
    L, r, g, b = lume(M), *(M[..., i].astype(int) for i in range(3))
    vuoti = np.zeros((H, META), bool)
    # la ringhiera diritta: un vuoto ogni 16, tutti uguali (la maggioranza dei vuoti del disegno, reso simmetrico)
    chiaro = (L[209 + DY:219 + DY] > 62).mean(0)
    pose = []
    for x in range(425 - 16 * 23, 480, 16):                            # il passo del disegno non e' proprio 16: si cerca il mezzo
        c = [chiaro[max(0, q - 4):q + 4].sum() - abs(q - x) * 0.05 for q in range(x - 5, x + 6)]
        pose.append(x - 5 + int(np.argmax(c)))
    voti = np.mean([(L[207 + DY:232 + DY, x - 7:x + 7] > 44) for x in pose if x > 62], 0)
    voti = (voti + voti[:, ::-1]) / 2 > 0.5
    n, lb = cv2.connectedComponents(voti.astype(np.uint8), connectivity=4)
    voti = np.isin(lb, [lb[5, 6], lb[18, 6]]) & (lb > 0)
    for x in pose + [490]:
        x0, x1 = max(54, x - 7), min(489, x + 7)
        vuoti[207 + DY:232 + DY, x0:x1] |= voti[:, x0 - x + 7:x1 - x + 7]
    # quella che scende: fra un balaustro e l'altro (il collo stretto, la pancia larga), dal corrimano alla base; i contorni
    # scuri restano
    v = cs.poligono([q([(508, 210), (597, 272), (597, 294), (508, 232)])], H, META)
    yy, xx = np.mgrid[:H, :META]
    for c in (501, 517.5, 534, 550.5, 567, 583.5, 600):
        giu = yy - DY - (210 + 0.697 * (c - 508))
        v &= np.abs(xx + 0.5 - c) > np.where(giu < 10, 3.0, 4.6)
    v &= (L > 44) | (b > g + 6)
    n, lb, sts, _ = cv2.connectedComponentsWithStats((~v).astype(np.uint8), connectivity=4)
    v |= np.isin(lb, [k for k in range(1, n) if sts[k, 4] < 10])          # i puntini in mezzo al vuoto
    n, lb, sts, _ = cv2.connectedComponentsWithStats(v.astype(np.uint8), connectivity=4)
    vuoti |= np.isin(lb, [k for k in range(1, n) if sts[k, 4] >= 12])
    return m & ~vuoti


def componi(R, el):
    sx, dx = meta(R, el), meta(R[:, ::-1], el)[:, ::-1]
    M = np.concatenate([sx, dx], 1)
    # il pavimento: il parquet della casa, sotto la scala, i pilastri della parete e le rampe
    P = np.zeros_like(M)
    st.pavimento(P, 'parquet', el, np.random.default_rng(61), TERRA, 0.16)
    s = scala_davanti(R)
    s = np.concatenate([s, scala_davanti(R)[:, ::-1]], 1)
    s |= cs.poligono([[(508, 262), (600, 326), (600, 300), (508, 240)], [(835, 262), (743, 326), (743, 300), (835, 240)]], 756, W)
    s[314:321, 510:536] = s[314:321, W - 536:W - 510] = True           # il piede dei pilastri
    terra = np.zeros((H, W), bool); terra[TERRA:] = True
    terra[DY:756 + DY] &= ~s
    terra[756 + DY:] = True
    M[terra] = P[terra]
    # la passatoia ai piedi della scala
    p = np.concatenate([passatoia(R), passatoia(R[:, ::-1])[:, ::-1]], 1)
    m = strappata(p, el)
    q = M[480 + DY:480 + DY + PASSATOIA, 615:W - 615]
    q[m] = p[m]
    # le porte in fondo alle balconate
    porta = ci._carica(el, PORTA[0])
    h, w = porta.shape[:2]
    for x in (PORTA[1], W - PORTA[1]):
        ci._metti(M, porta, x - w // 2, 151 - h)
    # i muri attorno: la fascia di sopra scende dritta fino alla trave, sotto i lati sono aperti
    A = M.copy()
    legno = ci._carica(el, 'boiserie')[..., :3].reshape(-1, 3)
    ll = legno @ np.array([0.3, 0.59, 0.11])
    toni = [legno[np.argsort(ll)[int(len(ll) * f)]] for f in (0.04, 0.3, 0.7)]
    el = dict(el)                                                      # la carta e il listello di questa parete
    os.makedirs(os.path.join(cs.ART, PARTI), exist_ok=True)
    for nome, q in (('carta_rampa', R[94:131, 614:652]), ('listello', R[149:156, 640:665]), ('listello_alto', R[149:156, 640:665])):
        el[nome] = {'file': PARTI + nome + '.png'}
        Image.fromarray(q).save(os.path.join(cs.ART, el[nome]['file']))
    ci.muri_carta(A, {}, el, 'carta_rampa', toni)
    ci.muri_carta(M, {'sinistra': (TERRA, SINISTRA), 'destra': (TERRA, DESTRA)}, el, 'carta_rampa', toni)
    M[:246, :54] = A[:246, :54]; M[:246, W - 54:] = A[:246, W - 54:]
    return M


CARTN, BALCONATA = 'pezzi/casa/ascensore/', 191                            # BALCONATA: la prima riga del suo pezzo

cs.STANZE[ZONA] = {
    'nome': 'La sala della rampa', 'dx': 0, 'ringhiere': {}, 'pezzi': {},
    'cose': {'balconata_sx': FRONTE, 'balconata_dx': FRONTE},
    'pavimento': [cs.rett(56, 328, W - 56, H - 58), cs.rett(0, 328, 58, SINISTRA - 4), cs.rett(W - 58, 328, W, DESTRA - 4),
                  cs.rett(634, 280, 710, 500), cs.rett(606, 246, 738, 302),                            # la scala, il pianerottolo
                  [(606, 246), (606, 302), (508, 233), (508, 166)], [(738, 246), (738, 302), (836, 233), (836, 166)],
                  cs.rett(58, 154, 510, 234), cs.rett(834, 154, W - 58, 234),                           # le balconate, le porte
                  cs.rett(PORTA[1] - 20, 146, PORTA[1] + 20, 156), cs.rett(W - PORTA[1] - 20, 146, W - PORTA[1] + 20, 156)],
    'chiusi_passi': [cs.rett(566, 326, 632, 494), cs.rett(712, 326, 778, 494),
                     cs.rett(508, 326, 540, 330), cs.rett(804, 326, 836, 330)],
    'rampe': [(508, 606, 166, 233, 0.71), (738, 836, 246, 302, -0.71)],
    'partenza': (672, 600), 'verso': (0, -1), 'finestre': [],
    # 'sotto': il buio sotto le balconate, che sfuma andando avanti (notte.py)
    'interno': {'muro': TERRA, 'varchi': {'sinistra': (TERRA, SINISTRA), 'destra': (TERRA, DESTRA)}, 'chiaro': 1.38,
                'sotto': [[-60, 540, TERRA, 450, 0.55], [W - 540, W + 60, TERRA, 450, 0.55]]},
    'altri': [[PARTI + 'lampadario_lungo.png', x, 540, 23, 540 - 1 - LAMPADARIO[1] + LUNGO] for x in (LAMPADARIO[0], W - LAMPADARIO[0])],
    'uscite': {'sinistra': {'rett': [0, 328, 16, SINISTRA - 4], 'entrata': [28, None], 'verso': [1, 0]},
               'destra': {'rett': [W - 16, 328, W, DESTRA - 4], 'entrata': [W - 28, None], 'verso': [-1, 0]},
               'porta_sx': {'rett': [PORTA[1] - 18, 146, PORTA[1] + 18, 160], 'entrata': [PORTA[1], 184], 'verso': [0, 1]},
               'porta_dx': {'rett': [W - PORTA[1] - 18, 146, W - PORTA[1] + 18, 160], 'entrata': [W - PORTA[1], 184],
                            'verso': [0, 1]},
               'nascosta': {'rett': [456, 328, 492, 336], 'entrata': [474, 354], 'verso': [0, 1]}}}


# la porta nascosta (31 dicembre 2026): Bru, "dietro alla scale col bivio sotto, mettiamo una porta se ci interagisci esce
# scritto 'It seems there was a door here hidden in the dark created by the stairs' you want to open it?". Sotto la
# balconata, accanto alla rampa di sinistra: della porta della casa si vede la parte sotto la trave, buia come la parete.
# Il testo e il Si'/No li fa la pagina (DIALOGO e NASCOSTA in modello.html); aperta, dentro c'e' la cabina dell'ascensore
NASCOSTA = {'x': 444, 'y': 265, 'w': 60, 'h': TERRA - 265, 'n': 7, 'ms': 75}
TESTO = ['It seems there was a door here hidden in the dark created by the stairs.', 'You want to open it?', 'Yes', 'No']


def porta_nascosta(M, el):
    """la porta chiusa nella mappa, i fotogrammi che si apre e la luce che ne esce; torna i dati per il json"""
    N = NASCOSTA
    x, y, w, h, n = (N[k] for k in 'xywhn')
    p = ci._carica(el, 'porta_arco')[-h:]
    muro = np.median(lume(M)[y + 14:y + h - 6, x - 90:x - 6])
    k = muro / np.median(p[..., :3] @ np.array([0.3, 0.59, 0.11]))
    p3 = np.clip(p[..., :3] * k * 1.02, 0, 255).astype(np.uint8)
    pieno = p[..., 3] > 127
    bal = os.path.join(cs.ART, cs.CART + ZONA[5:] + '/balconata_sx.png')      # la mensola della balconata le sta davanti
    if os.path.exists(bal):
        b = np.asarray(Image.open(bal))[y - BALCONATA:, x:x + w, 3]
        pieno = pieno & (b[:h] < 128)
    base = M[y:y + h, x:x + w].copy()
    base[pieno] = p3[pieno]
    # dentro: la cabina (casa_ascensore.png, casa_stanze.py), in penombra
    cab = np.asarray(Image.open(os.path.join(cs.ART, 'casa_ascensore.png')).convert('RGB'))
    with open(os.path.join(cs.ART, 'casa_ascensore.json'), encoding='utf-8') as g:
        y1 = json.load(g)['interno']['muro'] + 9
    a0, a1 = 6, w - 6                                                  # l'anta, dentro la cornice
    dentro = (cab[y1 - h:y1, cab.shape[1] // 2 - (a1 - a0) // 2:cab.shape[1] // 2 + (a1 - a0) // 2] * 0.86).astype(np.uint8)
    F = np.zeros((h, w * n, 4), np.uint8)
    for f in range(n):
        q = base.copy()
        if f:
            g = np.pi / 2 * 0.93 * f / (n - 1)
            la = max(4, int(round((a1 - a0) * np.cos(g))))
            q[:, a0:a1] = dentro
            for c in range(la):                                        # l'anta gira verso dentro, il cardine a sinistra
                s_ = int((c + 0.5) * (a1 - a0) / la)
                su = int(round(5 * np.sin(g) * c / la))
                col = p3[:, a0 + s_]
                q[:h - 1 - su, a0 + c] = (col[su:h - 1] * (1 - 0.30 * np.sin(g))).astype(np.uint8)
            q[:, a0 + la] = (q[:, a0 + la] * 0.4).astype(np.uint8)       # il taglio dell'anta
        F[:, f * w:(f + 1) * w, :3] = q
    F[..., 3] = 255
    os.makedirs(os.path.join(cs.ART, CARTN), exist_ok=True)
    Image.fromarray(F).save(os.path.join(cs.ART, CARTN + 'porta.png'))
    # la luce che esce, fredda come le candele: si somma alla luce della notte (prima che moltiplichi la scena), cosi' il
    # legno resta legno; piena nel vano, sul pavimento si allarga e si perde senza un bordo
    lw, lh = 260, h + 130
    yy, xx = np.mgrid[:lh, :lw] + 0.5
    giu = np.maximum(0, yy - h)
    lato = np.clip((24 + 0.36 * giu - np.abs(xx - lw / 2)) / (5 + 0.95 * giu) * 0.5 + 0.5, 0, 1)
    lato = lato * lato * (3 - 2 * lato)
    v = lato * np.where(yy < h, 0.72 + 0.10 * np.clip(yy / h, 0, 1), 0.62 * np.exp(-(giu / 44.0) ** 1.25) + 0.20 * np.exp(-giu / 5.0))
    q = np.clip((lh - yy) / 50, 0, 1)
    L = ((v * q * q * (3 - 2 * q))[..., None] * np.array([172, 196, 246])).round().astype(np.uint8)
    Image.fromarray(L).save(os.path.join(cs.ART, CARTN + 'luce.png'))
    M[y:y + h, x:x + w] = base
    return dict(N, file=CARTN + 'porta.png', maniglia=[x + 50, y + h - 36], zona=[x - 8, TERRA, x + w + 4, TERRA + 58],
                luce={'file': CARTN + 'luce.png', 'x': x + w // 2 - lw // 2, 'y': y, 'w': lw, 'h': lh}, testo=TESTO)


def lampadario(el):
    """il lampadario della casa con la catena piu' lunga: pende dal soffitto davanti alla balconata"""
    a = ci._carica(el, 'lampadario_catena')
    n = LUNGO - a.shape[0]
    assert n % 8 == 0                                                  # gli anelli si ripetono ogni 8 righe
    q = np.concatenate([a[:8][np.arange(n) % 8], a])
    Image.fromarray(q).save(os.path.join(cs.ART, PARTI + 'lampadario_lungo.png'))


def aggiungi(N):
    """la porta nascosta nel json della sala"""
    f = os.path.join(cs.ART, ZONA + '.json')
    with open(f, encoding='utf-8') as g:
        j = json.load(g)
    j['porta_nascosta'] = N
    with open(f, 'w', encoding='utf-8') as g:
        json.dump(j, g, indent=1, ensure_ascii=False)


def main():
    args = sys.argv[1:]
    el = json.load(open(os.path.join(cs.ART, ci.CART, 'elementi.json')))['elementi']
    prove = args[1] if len(args) > 1 else None
    if prove:
        os.makedirs(prove, exist_ok=True)
    if args[0] == '--passi':
        M = cs.leggi(ZONA).copy()
        N = porta_nascosta(M, el)
        M = cs.salva(M, ZONA)
        cs.scrivi(ZONA, M, None, prove)
        return aggiungi(N)
    D = Image.open(args[0]).convert('RGB')
    assert D.size == (1344, 756), D.size
    if prove and os.path.exists(os.path.join(prove, 'ricalco.png')):    # il ricalco gia' fatto
        R = np.asarray(Image.open(os.path.join(prove, 'ricalco.png')).convert('RGB'))
    else:
        a = np.asarray(D)
        R = cs.ricalca(a, np.ones(a.shape[:2], bool), 150).astype(np.uint8)
        if prove:
            Image.fromarray(R).save(os.path.join(prove, 'ricalco.png'))
    M = componi(R, el)
    N = porta_nascosta(M, el)
    M = cs.salva(M, ZONA)
    lampadario(el)
    z = np.zeros((H, META), bool)
    sx, dx = davanti(M[:, :META]), davanti(M[:, META:][:, ::-1])[:, ::-1]
    cs.scrivi(ZONA, M, {'balconata_sx': np.concatenate([sx, z], 1), 'balconata_dx': np.concatenate([z, dx], 1)}, prove)
    aggiungi(N)


if __name__ == '__main__':
    main()
