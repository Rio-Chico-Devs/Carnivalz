"""Il lago sotto la cascata, nella scena dell'albero (Bru, con due immagini di altri autori da cui si prendono solo
l'impostazione e la tecnica: "siccome a destra non si va, fai che tutta la parte a destra e' occupata da un lago ...
il laghetto sotto la cascata"; "rifacciamo proprio il fiume e la cascata sopra").

  - la rupe a destra (da x RUPE_X0 al bordo) piu' alta (FACCIA), con la stessa roccia di tutte le nostre rupi
    (scene_pianure.rupe), coerente col resto della scena;
  - sotto la rupe il lago: dalla riva di sinistra (mossa) fino al bordo della mappa a destra e giu' fino alla riva in
    basso, dove l'acqua esce nel ruscello che va al ruscello di Radenna (com'era). L'acqua, il letto, le fasce e la
    sabbia li fa acque.statica come per tutta l'acqua ferma; qui solo dove c'e' acqua (e il prato dove c'era il
    torrente vecchio fuori dal lago);
  - sul lago le luci del fondo che si muovono e i luccichii del sole: un pezzo a fotogrammi sopra la mappa (le linee
    delle celle, piu' chiare dove l'acqua e' bassa);
  - i pezzi: via quelli che finiscono nell'acqua o nella roccia (e l'albero in basso a destra, la chioma sul lago);
    sulle rive sassi e cespugli, sull'acqua le ninfee del disegno 166 di Bru (dal ricalco, ricalco_bru.py), cullate
    foglia per foglia; senza il ricalco quelle del ruscello (gli stessi gruppi, coi loro colori).

Lo chiama ombre_cose.rifai('albero') sulla mappa di base (lago()); i pezzi e le luci torrente_albero.py (posa()).
"""
import json
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import ruscello_radenna as rr      # noqa: E402
import ombre_nette as on           # noqa: E402

LIV = rr.LIV
W = 1280
# la parete: una sola, dritta sull'asse x (Bru: "la parete della cascata deve essere lineare, seguire l'asse x ...
# non ci devono essere cose oblique, fine"), da dove comincia il ripiano (a ponente finisce dritto) fino al bordo
# della mappa; alta FACCIA, col piede dov'era davanti alla bocca della grotta (ci si entra da li')
RUPE_X0 = 700                      # da qui a destra la parete
CIMA = 226                         # la riga della cima: una sola
FACCIA = 64                        # quanto e' alta: il piede a CIMA + FACCIA, dappertutto
# il lago tondeggiante (Bru: "creare figure rotondeggianti ... che rispettino i quadranti della griglia"; poi:
# "eliminiamo gli spigoli"): un rettangolo coi lati dritti sugli assi e gli angoli tondi, ogni angolo un quarto di
# cerchio vero, a pixel (non piu' a scalini di celle), col centro su un nodo della GRIGLIA e il raggio in celle.
# In alto lo taglia il piede della parete; a destra esce dalla mappa
GRIGLIA = 16
# il rettangolo del lago (sinistra, cima, destra fuori dalla mappa, fondo) e i raggi degli angoli tondi, in celle: in
# alto a sinistra contro la parete piccolo, in basso a sinistra grande (verso il ruscello che esce)
LAGO_RETT = (960 - 112, 288, 1296, 656)
LAGO_RAGGI = (4, 10)
# il ruscello che esce in basso: dritto, fra queste colonne (da, a esclusa); dove si attacca al lago, e dove il lago
# tocca il piede della parete, gli spigoli rimasti si arrotondano con un raccordo di RACCORDO pixel
USCITA = (1028, 1083)
RACCORDO = 16
GROTTA = (872 - 112, 32, 30)       # la bocca della grotta nella parete: mezzo, larghezza, altezza
# la parete ricalcata dall'esempio di Bru (ricalco_esempio.py): i ruoli e dove va ogni pezzo (dal nostro x0 al nostro
# x1, dalla colonna c0 del ricalco): la rupe bassa a sinistra, quella a sinistra della cascata, quella a destra
PARETE_ESEMPIO = os.path.join(LIV, 'terreni', 'parete_esempio.png')
# Bru, col suo disegno 149: "lo voglio esattamente cosi'". Il ricalco (ricalco_bru.py) da x 796 a destra: la forma del
# lago (le sue classi acqua e schiuma, sotto la parete), i massi che non si attraversano, e i suoi colori sulla mappa
# alla fine dell'acqua (acque.statica)
LAGO_BRU = os.path.join(LIV, 'terreni', 'lago_bru.png')
LAGO_BRU_CLASSI = os.path.join(LIV, 'terreni', 'lago_bru_classi.png')
PARETE_PEZZI = [(700, 794, 0), (794, 1104, 94), (1152, 1280, 404)]
CORPO = (103, 196, 199)            # l'acqua nella mappa di base (acque.statica la riconosce e la rifa')
# la pietra della rupe di prima (per trovarne la cima)
PIETRA = [(222, 223, 216), (191, 192, 186), (161, 162, 156), (124, 134, 122), (73, 106, 104)]
LUCI_LAGO = 'pezzi/pianure/lago_luci.png'
# il fiume sul ripiano (Bru: la cascata "e' troppo attaccata alla riva, mettila piu' in la'"): entra dall'alto dove
# entrava e curva verso il mezzo della rupe, dove cade nel lago lontano dalle rive
# (Bru: "niente obliquo, tutto a percorsi squadrati"): il fiume scende dritto dall'alto fino al bordo, largo uguale
FIUME = [(1128, -12), (1128, 300)]
LARGO_FIUME = 50
# i pezzi da spostare, (file, x, y) -> (x, y): per il fiume dritto l'albero alto che stava sulla sua strada, piu' a
# destra; poi (Bru: "spostare gli elementi piu' in la' per dare piu' spazio al lago ... nella parte sinistra non abbiamo
# un granche'") il grande albero con la grotta dietro (GROTTA), i coniglietti fra le radici e lo slime vanno a ponente
# di SPOSTO pixel (fin dove le radici restano fuori dalla strada) e il lago si allarga (LAGO_RETT); il sasso che levita
# finirebbe sotto la chioma: va a ponente della strada
SPOSTO = 112
SPOSTA = {('pezzi/piante138/albero_alto_138_specchio.png', 1160, 150): (1212, 150),
          ('pezzi/piante138/albero_alto_grande_138.png', 836, 433): (836 - SPOSTO, 433),
          ('pezzi/pianure/coniglio_1.png', 806, 441): (806 - SPOSTO, 441),
          ('pezzi/pianure/coniglio_2.png', 836, 455): (836 - SPOSTO, 455),
          ('pezzi/pianure/slime.png', 742, 486): (712, 506),
          ('pezzi/volante/volante_lungo.png', 620, 250): (392, 250)}
# le cose della scena di prima che un errore aveva tolto: gli alberi a ponente (lo spostamento qui sopra, fatto per
# nome, li aveva ammucchiati tutti dove andava solo quello sul fiume) e i sassi e il cespuglio che avevano il nome di
# quelli della riva; tornano dov'erano
RIMESSI = [['pezzi/piante138/albero_alto_138_specchio.png', 54, 420, 92, 225],
           ['pezzi/piante138/albero_alto_138_specchio.png', 96, 150, 92, 225],
           ['pezzi/piante138/albero_alto_138_specchio.png', 150, 700, 92, 225],
           ['pezzi/piante138/albero_alto_138_specchio.png', 300, 118, 92, 225],
           ['pezzi/piante138/albero_alto_138_specchio.png', 830, 96, 92, 225],
           ['pezzi/pasto/fusi/masso_basso_4.png', 210, 520, 15, 15],
           ['pezzi/pasto/fusi/sasso_4.png', 420, 450, 9, 15],
           ['pezzi/pasto/fusi/sassolino_2.png', 436, 456, 7, 10],
           ['pezzi/piante138/cespuglio_138_2.png', 700, 640, 22, 29]]
# l'acqua viva del lago (Bru: "un design piu' realistico, soprattutto le onde e gli effetti dell'acqua"): un pezzo a
# fotogrammi sopra la mappa; in un giro tutto quello che si muove torna dov'era
N_LUCI, MS_LUCI = 48, 100      # 4,8 secondi
GIRI_LUCI = 4                  # le caustiche vicino alla riva: quattro giri per giro
TRATTO_RIVA = 12               # la schiuma che lambisce le spiaggette: a tratti di tanti pixel, ognuno col suo tempo
# lo scintillio del lago (Bru: "lo stesso scintillio lo voglio nel lago al posto di quello attuale che e' orribile"): al
# posto delle onde del vento (creste chiare e valli scure a trattini) i luccichii del fiume (LUCCICHIO), sparsi
# sull'acqua fonda (non sotto la parete, non sulla riva), uno ogni tanti pixel d'acqua in un giro, che vanno piano
# verso valle (pixel a fotogramma)
SCINTILLE_LAGO = dict(ogni=260, vel=0.3)
# (il riflesso della parete nell'acqua sotto di lei non c'e' piu': nel disegno 166 di Bru l'acqua sotto la parete e'
# la sua, col filo di schiuma e i sassi del fondo, e la fascia blu del riflesso la copriva con una riga dritta)
# gli anelli che la cascata allarga sul lago (ellissi: la vista schiaccia), si rompono invecchiando
ANELLI = dict(n=3, r0=40, r1=84, schiaccia=0.42, pezzi=22, rompi=0.9, y=298)
# la schiuma che dalla cascata va alla deriva verso il ruscello d'uscita, a ciuffetti che si sciolgono
DERIVA = dict(n=48, corsa=46, esp=2.4)
# lo scintillio dell'acqua che corre (Bru: "miglioriamo lo scintillio dell'acqua nel fiume elimina i trattini e linee
# della corrente nel fiume e nei collegamenti del fiume al laghetto"): niente trattini; luccichii del sole a pixel
# netti che si accendono e si spengono e intanto vanno con la corrente, piano. La vita di un luccichio, fotogramma per
# fotogramma: i pixel (dx, dy, tono), tono 0 il bianco, 1 il chiaro, 2 il tenue; il punto si accende, si apre a stella,
# si richiude e si spegne. Quelli grandi aprono la stella di due pixel
LUCCICHIO = [[(0, 0, 2)], [(0, 0, 1)], [(0, 0, 0), (-1, 0, 2), (1, 0, 2), (0, -1, 2), (0, 1, 2)],
             [(0, 0, 0), (-1, 0, 1), (1, 0, 1), (0, -1, 1), (0, 1, 1)],
             [(0, 0, 0), (-1, 0, 2), (1, 0, 2), (0, -1, 2), (0, 1, 2)], [(0, 0, 1)], [(0, 0, 2)]]
LUCCICHIO_GRANDE = [[(0, 0, 2)], [(0, 0, 1)], [(0, 0, 0), (-1, 0, 1), (1, 0, 1), (0, -1, 1), (0, 1, 1)],
                    [(0, 0, 0), (-1, 0, 1), (1, 0, 1), (0, -1, 1), (0, 1, 1), (-2, 0, 2), (2, 0, 2), (0, -2, 2),
                     (0, 2, 2)],
                    [(0, 0, 0), (-1, 0, 1), (1, 0, 1), (0, -1, 1), (0, 1, 1)], [(0, 0, 1)], [(0, 0, 2)]]
TONI_LUCCICHIO = [(255, 255, 246), (214, 255, 244), (166, 230, 228)]
# nel ruscello d'uscita: quanti, da dove e per quanto scendono, quanti pixel a fotogramma
SCINTILLE_USCITA = dict(n=22, da=606, corsa=110, vel=0.7)


def luccichio(eta, grande=False):
    """i pixel (dx, dy, colore) di un luccichio all'eta' eta (in fotogrammi), o [] se e' spento"""
    vita = LUCCICHIO_GRANDE if grande else LUCCICHIO
    if not 0 <= eta < len(vita):
        return []
    return [(dx, dy, TONI_LUCCICHIO[t]) for (dx, dy, t) in vita[eta]]


def _h(*k):
    v = 0
    for q in k:
        v = ((v ^ (int(q) + 0x9E3779B9)) * 2654435761 + 12345) & 0xFFFFFFFF
    v ^= v >> 15
    return (v * 2246822519 & 0xFFFFFFFF) / 4294967296.0


def riva_sinistra(y):
    """la riva di sinistra del lago alla riga y (fino a dove esce il ruscello)"""
    x = 998 + 10 * np.sin(y / 37.0) + 5 * np.sin(y / 13.0 + 1.0)
    if y > 600:                                   # in fondo si stringe verso il ruscello che esce
        x += (y - 600) * 0.75
    return x


def riva_sotto(x):
    """la riva in basso del lago alla colonna x"""
    return 628 + 9 * np.sin(x / 31.0) + 4 * np.sin(x / 11.0 + 2.0)


def maschere(C, altro=None):
    """la parete dritta (da RUPE_X0, dalla riga CIMA, alta FACCIA) e il lago sotto (LAGO_RETT con gli angoli tondi,
    il ruscello d'uscita dritto, i raccordi tondi)"""
    H = C.shape[0]
    cima = np.full(W, CIMA, int)
    fondo = cima + FACCIA
    yy, xx = np.mgrid[0:H, 0:W]
    rupe = (xx >= RUPE_X0) & (yy >= CIMA) & (yy < CIMA + FACCIA)
    G = GRIGLIA
    x0, y0, x1, y1 = LAGO_RETT
    rt, rb = LAGO_RAGGI[0] * G, LAGO_RAGGI[1] * G
    px, py = xx + 0.5, yy + 0.5                     # il mezzo dei pixel
    lago = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    for (ax_, ay_, r_, su) in ((x0 + rt, y0 + rt, rt, True), (x0 + rb, y1 - rb, rb, False)):
        angolo = (px < ax_) & ((py < ay_) if su else (py > ay_))
        lago &= ~angolo | ((px - ax_) ** 2 + (py - ay_) ** 2 <= r_ * r_)
    lago &= yy >= CIMA + FACCIA                     # l'acqua tocca il piede della parete
    lago |= (xx >= USCITA[0]) & (xx < USCITA[1]) & (yy >= y1 - rb)      # il ruscello che esce in basso, dritto
    return rupe, lago_bru(tondo(lago, RACCORDO)), cima, fondo


def lago_bru(lago):
    """il lago col ricalco del disegno di Bru: da X0 a destra la sua acqua (sotto la parete), fuori dalla cascata (che
    resta la nostra)"""
    if not os.path.exists(LAGO_BRU_CLASSI):
        return lago
    import ricalco_bru as rb
    cl = np.asarray(Image.open(LAGO_BRU_CLASSI))
    H = cl.shape[0]
    yy, xx = np.mgrid[0:H, 0:W]
    a0, b0, a1, b1 = rb.CASCATA
    sua = (xx >= rb.X0) & ~((xx >= a0) & (xx < a1) & (yy >= b0) & (yy < b1))
    acqua = ((cl == rb.K['acqua']) | (cl == rb.K['schiuma']) | (cl == rb.K['bassa'])) & (yy >= CIMA + FACCIA)
    return np.where(sua, acqua, lago)


def massi_bru():
    """i massi del disegno di Bru che non si attraversano: i sassi grandi fuori dall'acqua e dalla parete"""
    if not os.path.exists(LAGO_BRU_CLASSI):
        return None
    import acque
    import ricalco_bru as rb
    cl = np.asarray(Image.open(LAGO_BRU_CLASSI))
    H = cl.shape[0]
    yy = np.mgrid[0:H, 0:W][0]
    pie = (cl == rb.K['pietra']) & ~((yy >= CIMA) & (yy < CIMA + FACCIA))
    lab, n = rb._componenti(pie)
    out = np.zeros(cl.shape, bool)
    for i in range(1, n + 1):
        m = lab == i
        if m.sum() >= 50:
            out |= m
    return acque._entro(out, 1)


def tondo(m, r):
    """gli spigoli di m arrotondati col raggio r: chiusa (le punte di terra fra l'acqua) e aperta (le punte d'acqua);
    ai bordi della mappa niente (la forma continua di la')"""
    import acque
    k = 4 * r + 4
    p = np.pad(m, k, mode='edge')
    p = ~acque._entro(~acque._entro(p, r), r)
    p = acque._entro(~acque._entro(~p, r), r)
    return p[k:-k, k:-k]


def bocca():
    """dove si apre la bocca della grotta nella parete (come scene_pianure.rupe la disegna)"""
    cx, larga, alta = GROTTA
    yy, xx = np.mgrid[0:720, 0:W]
    yb = CIMA + FACCIA - 1
    dx = (xx - cx) / (larga / 2.0)
    dy = (yb - yy) / float(alta)
    return (yy >= CIMA) & (yy <= yb) & (dy >= 0) & (dx * dx + np.maximum(0, dy - 0.45) ** 2 / 0.55 ** 2 <= 1.0)


def dipingi_rupe(C, cima):
    """la parete con la stessa roccia di tutte le nostre rupi (scene_pianure.rupe: le cenge chiare, le crepe in
    verticale, chiara in cima e scura in fondo, l'erba che pende dal bordo, la bocca della grotta), dritta"""
    import scene_pianure as sp
    H = C.shape[0]
    M = 12                                          # colonne in piu' a destra: niente orlo scuro sul bordo della mappa
    out = np.concatenate([C, np.repeat(C[:, -1:], M, 1)], 1).astype(float)
    c = np.concatenate([cima, np.repeat(cima[-1:], M)])
    yy = np.arange(H)[:, None]
    alto = yy < c[None, :]
    alto[:, :RUPE_X0] = False                       # a ponente il ripiano finisce dritto
    # la parete a colonne di blocchi come l'esempio di Bru (scene_pianure.parete_colonne); niente ripiani d'erba
    # dietro la cascata
    parete, _, bocche = sp.parete_colonne(out, alto, FACCIA, np.random.default_rng(71), caverne=[GROTTA], seme=71,
                                          senza_ripiani=[(1080, 1180)])
    # Bru: "ricalca esattamente l'esempio": sopra le colonne la parete ricalcata dalla scena di Bru
    # (terreni/parete_esempio.png, ricalco_esempio.py), pezzo per pezzo; la bocca della grotta e il suo orlo restano,
    # dietro la cascata la parete a colonne. Poi: "sembrano ancora blurry". I colori della rupe dell'esempio passano
    # dall'uno all'altro a gradini morbidi, coi pixel grossi della scena: qui ognuno va in una di cinque tinte nette
    # della pietra del lago (acque.PIETRA_LAGO, la stessa dei sassi della riva: la fuga, l'ombra, il corpo, la faccia,
    # la luce, chiare rispetto al prato quanto nell'esempio) e la sua erba che pende nei gradini del nostro prato; i
    # bordi fra una tinta e l'altra si lisciano al pixel (via le scalette di tre pixel) e le facce prendono in alto il
    # loro filo di luce
    import acque
    import ombre_nette as on_
    import ricalco_esempio as re_
    R = np.asarray(Image.open(PARETE_ESEMPIO)).astype(int)
    lum = np.array([0.299, 0.587, 0.114])
    CP = np.array(re_.COLORI_PARETE, float)
    LP = CP @ lum
    verde = (CP[:, 1] > CP[:, 0] + 12) & (CP[:, 1] > CP[:, 2] + 12)
    scala = (on_.RAMPA[3] @ lum) / LP[-2]                        # il nostro prato / il suo (l'ultimo verde)
    gradino = np.array([int(np.abs(on_.RAMPA @ lum - l_ * scala).argmin()) - 3 for l_ in LP])
    # le classi: 0 fuga, 1 ombra, 2 corpo, 3 faccia, 4 luce (la roccia, per la sua luce nell'esempio); 10 + g l'erba
    classe = np.where(verde, 10 + gradino, np.digitize(LP, (74, 96, 120, 150)))
    TINTA = acque.PIETRA_LAGO[[1, 3, 4, 5, 6]]
    Q = classe[R]
    k3 = np.array([1, 2, 1], float) / 4

    def liscio(m):
        m = np.apply_along_axis(lambda r_: np.convolve(np.pad(r_, 1, mode='edge'), k3, 'valid'), 1, m)
        return np.apply_along_axis(lambda c_: np.convolve(np.pad(c_, 1, mode='edge'), k3, 'valid'), 0, m)
    cl = np.unique(Q)
    forza = np.stack([liscio((Q == c_).astype(float)) for c_ in cl])
    Q = cl[forza.argmax(0)]
    pq = np.pad(Q, 1, mode='edge')
    sopra = pq[:-2, 1:-1]
    Q = np.where((Q == 3) & (sopra != 3) & (sopra != 4) & (sopra < 10), 4, Q)     # il filo di luce in cima alle facce
    # sotto l'erba che pende la roccia e' in ombra (come nell'esempio): fra un ciuffo e l'altro, fin dove scendono i
    # ciuffi li' attorno, la fuga; sotto le punte due pixel d'ombra
    erba_q = Q >= 10
    righe = np.arange(Q.shape[0])[:, None]
    giu = np.where(erba_q & (righe < 16), righe, -1).max(0)            # fin dove scende l'erba, colonna per colonna
    pg = np.pad(giu, 3, mode='edge')
    giu = np.max(np.stack([pg[i:i + len(giu)] for i in range(7)]), 0)     # e li' attorno (tre pixel per parte)
    Q = np.where(~erba_q & (righe <= giu[None]), 0,
                 np.where(~erba_q & (righe <= giu[None] + 2) & (Q >= 2), 1, Q))
    kk = on_._indici(np.rint(out[CIMA - 1:CIMA, :W]).astype(int))[0]
    kk = np.where(kk >= 0, kk, 3)
    orlo = acque_entro(bocche, 1.5)
    for (a0, a1, c0) in PARETE_PEZZI:
        xs = np.arange(a0, a1)
        for r in range(min(FACCIA, Q.shape[0])):
            y = CIMA + r
            q_ = Q[r, c0 + (xs - a0)]
            ok = parete[y, xs] & ~orlo[y, xs]
            col = np.where((q_ >= 10)[:, None], on_.RAMPA[np.clip(kk[xs] + q_ - 10, 0, 4)],
                           TINTA[np.clip(q_, 0, 4)])
            out[y, xs[ok]] = col[ok]
    C = C.copy()
    C[:, RUPE_X0:] = np.rint(out[:, RUPE_X0:W]).astype(int)
    return C


def acque_entro(m, r):
    import acque
    return acque._entro(m, r)


def lago(C):
    """sulla mappa di base (RGB int): la rupe nuova e il lago; il prato dove c'era il torrente vecchio fuori dal lago.
    Torna la mappa e il lago (per i passi)"""
    import torrente_albero as ta
    import scene_pianure as sp
    H = C.shape[0]
    fiume = sp.maschera_ruscello(H, FIUME, (LARGO_FIUME, LARGO_FIUME))
    rupe, lag, cima, fondo = maschere(C, fiume)
    acq = ta._acqua(C)
    cont = np.zeros(acq.shape, bool)
    for c in ta.CONTORNI:
        cont |= np.all(C == np.array(c), -1)
    yy, xx = np.mgrid[0:H, 0:W]
    # il torrente vecchio (sul ripiano e sotto la rupe, fuori dal lago e dal fiume nuovo), coi sassolini della sua
    # riva, torna prato (il prato del seme della zona)
    prato = on._indici(C) >= 0
    vecchio = (acq | cont) & ~lag & ~rupe & ~fiume & ((xx > 960) | os.path.exists(LAGO_BRU_CLASSI) & (xx >= 796))
    for _ in range(2):
        q = np.pad(vecchio, 1)
        vecchio |= (q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:]) & ~prato & ~lag & ~rupe & ~fiume
    R = on.prato_rifatto('albero', H)
    C = C.copy()
    C[vecchio] = np.rint(R[vecchio]).astype(int)
    # la pietra della rupe di prima (e la sua bocca scura) fuori dalla parete nuova torna prato: sopra la cima e,
    # davanti alla grotta, sotto il piede
    roccia = np.zeros((H, W), bool)
    for c in PIETRA + [(24, 22, 36)]:
        roccia |= np.all(C == np.array(c), -1)
    su = roccia & ~rupe & ~lag & (yy >= 140) & (yy < 340) & (xx >= RUPE_X0 - 4)
    C[su] = np.rint(R[su]).astype(int)
    # il fiume nuovo fino al bordo della rupe
    C[fiume & (yy < cima[None, :])] = CORPO
    C = dipingi_rupe(C, cima)
    C[lag] = CORPO
    return C, lag | (rupe & ~bocca())


def _parete_mask(H):
    """la parete (non e' riva: l'acqua ci batte contro senza lambire)"""
    yy, xx = np.mgrid[0:H, 0:W]
    return (yy < CIMA + FACCIA) & (xx >= RUPE_X0)


def _caustiche(X, Y, mm, f, n, rw):
    """le luci del fondo dove l'acqua e' bassa: i bordi delle celle di Worley mossi dal rumore (linee di un pixel)"""
    tt = 2 * np.pi * GIRI_LUCI * f / n
    P = 16.0
    xw = X + rw + 2.0 * np.cos(tt + Y / 19.0)
    yw = Y - rw + 2.0 * np.sin(tt + X / 23.0)
    cx0, cy0 = np.floor(xw / P).astype(int), np.floor(yw / P).astype(int)
    f1 = np.full(mm.shape, 1e9)
    f2 = np.full(mm.shape, 1e9)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx, cy = cx0 + dx, cy0 + dy
            h1 = ((cx * 73856093) ^ (cy * 19349663)) & 0xFFFF
            fa = h1 / 65536.0 * 6.283
            jx = (((cx * 83492791) ^ (cy * 2654435)) & 0xFFFF) / 65536.0 - 0.5
            jy = (((cx * 2971215) ^ (cy * 9737333)) & 0xFFFF) / 65536.0 - 0.5
            px = (cx + 0.5 + 0.35 * np.cos(fa * 1.3 + tt) + jx * 0.6) * P
            py = (cy + 0.5 + 0.35 * np.sin(fa + tt) + jy * 0.6) * P
            d = np.hypot(xw - px, yw - py)
            f2 = np.where(d < f1, f1, np.minimum(f2, d))
            f1 = np.minimum(f1, d)
    return (f2 - f1 < 0.9) & mm


def acqua_bru(forma):
    """l'acqua del ricalco del disegno di Bru (le classi acqua e schiuma di ricalco_bru), coi suoi colori: per chi cerca
    l'acqua nella mappa oltre ai colori della nostra tavolozza"""
    if not os.path.exists(LAGO_BRU_CLASSI):
        return np.zeros(forma, bool)
    import ricalco_bru as rb
    cl_ = np.asarray(Image.open(LAGO_BRU_CLASSI))
    return (cl_ == rb.K['acqua']) | (cl_ == rb.K['schiuma'])


def luci(img, n=N_LUCI):
    """l'acqua viva del lago: i fotogrammi (RGBA, grandi come il riquadro dell'acqua sotto la parete, ruscello
    d'uscita compreso) e l'angolo. Dal basso in su: le caustiche dove l'acqua e' bassa, gli anelli della cascata, la
    schiuma alla deriva, lo scintillio nel ruscello d'uscita, la schiuma che lambisce le spiaggette, lo scintillio del
    lago"""
    import math
    import acque
    H = img.shape[0]
    top = CIMA + FACCIA
    m = np.zeros(img.shape[:2], bool)
    for c in acque.PAL.reshape(-1, 3):
        m |= np.all(img == c, -1)
    m |= np.all(img == acque.SCHIUMA, -1)
    m |= acqua_bru(m.shape)                          # l'acqua del disegno di Bru, coi suoi colori
    yy, xx = np.mgrid[0:H, 0:W]
    m &= (xx >= RUPE_X0) & (yy >= top)
    ys, xs = np.nonzero(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    mm = m[y0:y1, x0:x1]
    # la riva ricalcata (acque._riva_ricalco): la sua acqua conta per la distanza dalla riva, ma li' non si disegna (il
    # ripiano coi sassi sommersi e le righe chiare sta fermo; le onde si spengono prima di arrivarci)
    tutta = m | acque.di_colori(img, acque.colori_acqua_riva())
    suo = np.zeros(img.shape[:2], bool)
    if os.path.exists(LAGO_BRU_CLASSI):                 # l'acqua del ricalco di Bru (anche le sue ombre scure)
        import ricalco_bru as rb
        cl_ = np.asarray(Image.open(LAGO_BRU_CLASSI))
        suo = (cl_ == rb.K['acqua']) | (cl_ == rb.K['schiuma'])
        tutta = tutta | suo
    tutta = tutta[y0:y1, x0:x1]
    suo = suo[y0:y1, x0:x1]
    prof = acque.distanza(tutta, 80)
    Hh, Ww = mm.shape
    Y, X = np.mgrid[y0:y1, x0:x1].astype(float)
    rw = (np.asarray(__import__('prato').liscio(Hh, Ww, 20, 20, 61)) - 0.5) * 10
    # la riva ricalcata (acque.RIVA): il filo chiaro, il ripiano e le righe sono fermi nella mappa; qui il filo luccica a
    # tratti (l'acqua che sale sui sassi e torna giu')
    filo0 = np.all(img == acque.FILO_RIVA[0], -1)
    filo_b = filo0[y0:y1, x0:x1]
    filo2_b = (np.all(img == acque.FILO_RIVA[1], -1) & acque._entro(filo0, 1.5))[y0:y1, x0:x1]
    vicino_riva = acque._entro(filo0, 34)[y0:y1, x0:x1]       # (li' le caustiche no: c'e' il ripiano ricalcato)
    cy_, cx_ = np.arange(y0, y1) // TRATTO_RIVA, np.arange(x0, x1) // TRATTO_RIVA
    tc = {(a, b): int(_h(a, b, 77) * n) for a in set(cy_.tolist()) for b in set(cx_.tolist())}
    tempo = np.array([[tc[(a, b)] for b in cx_] for a in cy_])
    # la cascata: il mezzo del suo piede; la via della schiuma fino al ruscello d'uscita
    pz = json.load(open(os.path.join(LIV, 'albero_pezzi.json'), encoding='utf-8'))['pezzi']
    cas = [p for p in pz if p[0] == 'pezzi/pianure/cascata_albero.png'][0]
    acx, acy = cas[1], ANELLI['y']
    via = np.array([(acx, acy + 14), (1100, 420), (1072, 540), ((USCITA[0] + USCITA[1]) / 2.0, 640)], float)
    tratti = np.r_[0, np.cumsum(np.hypot(*np.diff(via, axis=0).T))]

    def lungo(s_):
        s_ = min(max(s_, 0.0), tratti[-1] - 1e-6)
        i = int(np.searchsorted(tratti, s_, 'right') - 1)
        return via[i] + (via[i + 1] - via[i]) * (s_ - tratti[i]) / (tratti[i + 1] - tratti[i])

    ang = np.arctan2((Y - acy) / ANELLI['schiaccia'], X - acx)
    # dove nascono i luccichii del lago: su tutta l'acqua (anche quella scura del disegno di Bru, dove e' fonda), ma
    # non vicino alla riva, non sotto la parete, non nel ruscello d'uscita (li' hanno i loro)
    superficie = mm | suo
    dove = superficie & (prof >= 6) & (Y >= top + 14) & ~vicino_riva & ~((Y >= SCINTILLE_USCITA['da'] - 6) &
                                                                        (X >= USCITA[0] - 8) & (X <= USCITA[1] + 8))
    cand = list(zip(*np.nonzero(dove)))
    lampi = [(cand[int(_h(k, 1, 83) * len(cand))], int(_h(k, 2, 83) * n), _h(k, 3, 83) < 0.2)
             for k in range(int(dove.sum()) // SCINTILLE_LAGO['ogni'])]
    fot = []
    for f in range(n):
        t = f / float(n)
        a = np.zeros((Hh, Ww, 4))

        def metti(q, col):
            a[q, :3] = col if np.ndim(col) == 1 else col[q]
            a[q, 3] = 255
        # le caustiche, solo dove l'acqua e' bassa
        linea = _caustiche(X - x0, Y - y0, mm, f, n, rw) & (prof < 7) & (Y >= top + 4) & ~vicino_riva & ~suo
        # (nell'acqua bassa del disegno di Bru le luci sul fondo le ha disegnate lui)
        metti(linea, np.where((prof < 3)[..., None], np.array([212, 255, 242]), np.array([170, 236, 230])))
        # gli anelli della cascata
        A_ = ANELLI
        for k in range(A_['n']):
            eta = (t + k / float(A_['n'])) % 1.0
            R_ = A_['r0'] + (A_['r1'] - A_['r0']) * eta
            dentro = ((X - acx) / R_) ** 2 + ((Y - acy) / (R_ * A_['schiaccia'])) ** 2 <= 1
            pd = np.pad(dentro, 1)
            bordo = dentro & ~(pd[:-2, 1:-1] & pd[2:, 1:-1] & pd[1:-1, :-2] & pd[1:-1, 2:]) & mm
            seg = np.floor((ang + np.pi) / (2 * np.pi) * A_['pezzi']).astype(int)
            tieni = np.array([_h(k, s_, 91) for s_ in range(A_['pezzi'] + 1)])[seg] > eta * A_['rompi']
            col = (200, 246, 236) if eta < 0.3 else ((168, 230, 230) if eta < 0.6 else (130, 204, 218))
            metti(bordo & tieni, np.array(col))
        # la schiuma alla deriva: ciuffetti che nascono vicino alla cascata e si sciolgono andando verso l'uscita
        D_ = DERIVA
        for k in range(D_['n']):
            eta = (t + _h(k, 1, 61)) % 1.0
            s0 = (_h(k, 2, 61) ** D_['esp']) * tratti[-1] * 0.85
            lato = (_h(k, 3, 61) - 0.5) * (40 + s0 * 0.35)
            s_ = s0 + eta * D_['corsa'] * (1.0 - 0.4 * s0 / tratti[-1])
            P_, P2 = lungo(s_), lungo(s_ + 1)
            tg = (P2 - P_) / (np.hypot(*(P2 - P_)) + 1e-9)
            px_, py_ = P_ + np.array([-tg[1], tg[0]]) * lato
            px_ += 1.5 * math.sin(2 * math.pi * (2 * t + _h(k, 4, 61)))
            ix, iy = int(round(px_)) - x0, int(round(py_)) - y0
            grande = s0 < tratti[-1] * 0.25
            if eta < 0.12 or eta > 0.85 or s0 > tratti[-1] * 0.6:
                forma = [(0, 0, 1)]
            elif grande and _h(k, 5, 61) < 0.5:
                forma = [(0, 0, 0), (1, 0, 0), (2, 0, 1), (0, 1, 1), (1, 1, 0)]
            elif _h(k, 5, 61) < 0.6:
                forma = [(0, 0, 0), (1, 0, 1)]
            else:
                forma = [(0, 0, 0), (1, 0, 0), (0, 1, 1)]
            for (dx, dy, tono) in forma:
                if 0 <= iy + dy < Hh and 0 <= ix + dx < Ww and mm[iy + dy, ix + dx]:
                    a[iy + dy, ix + dx, :3] = (220, 250, 246) if tono == 0 else (168, 230, 230)
                    a[iy + dy, ix + dx, 3] = 255
        # lo scintillio nel ruscello d'uscita: luccichii che si accendono e si spengono e intanto scendono piano
        C_ = SCINTILLE_USCITA
        for k in range(C_['n']):
            eta = (f - int(_h(k, 2, 71) * n)) % n
            pixel = luccichio(eta, _h(k, 4, 71) < 0.25)
            if not pixel:
                continue
            ix = int(round(USCITA[0] + 6 + _h(k, 1, 71) * (USCITA[1] - USCITA[0] - 12))) - x0
            iy = int(round(C_['da'] + _h(k, 3, 71) * C_['corsa'] + eta * C_['vel'])) - y0
            for (dx, dy, col) in pixel:
                j_, i_ = iy + dy, ix + dx
                if 0 <= j_ < Hh and 0 <= i_ < Ww and mm[j_, i_] and Y[j_, i_] >= C_['da'] + 8:
                    a[j_, i_, :3] = col
                    a[j_, i_, 3] = 255
        # l'acqua sale sui sassi a tratti (il filo si fa bianco, poi anche il secondo pixel) e torna giu'
        fase = (f + tempo) % n
        metti(filo2_b & (fase >= 1) & (fase <= 2), np.array(acque.FILO_RIVA[0]))
        metti(filo_b & (fase <= 3), np.array(acque.SCHIUMA))
        # lo scintillio del lago: i luccichii del fiume, che si accendono, si aprono a stella, si spengono e intanto
        # vanno piano verso valle
        for (yv, xv), nasce, grande in lampi:
            eta = (f - nasce) % n
            pixel = luccichio(eta, grande)
            if not pixel:
                continue
            iy = yv + int(round(eta * SCINTILLE_LAGO['vel']))
            for (dx, dy, col) in pixel:
                j_, i_ = iy + dy, xv + dx
                if 0 <= j_ < Hh and 0 <= i_ < Ww and superficie[j_, i_]:
                    a[j_, i_, :3] = col
                    a[j_, i_, 3] = 255
        fot.append(a)
    return fot, (int(x0), int(y0))


# ---------------------------------------------------------------- i pezzi e le luci
NINFEE_LAGO = [('ninfee_loto_poche', 1150, 420), ('ninfee_fiori_poche', 1228, 592), ('ninfee_fiori_poche', 968, 540)]
RIVA = [('pezzi/ruscello/fusi/masso_muschio_1.png', 1050, 214),
        ('pezzi/ruscello/fusi/masso_muschio_9.png', 1180, 200), ('pezzi/pianure/masso_bagnato.png', 1140, 232),
        ('pezzi/pianure/sporgenza_bagnata_1.png', 1104, 268),
        ('pezzi/pianure/sporgenza_bagnata_2.png', 1139, 282),
        ('pezzi/piante138/cespuglio_138_7.png', 838, 396), ('pezzi/pasto/fusi/masso_basso_4.png', 836, 322),
        # (nel disegno 166 il cespuglio sopra la spiaggia di sotto c'e' di nuovo, accanto ai suoi massi)
        ('pezzi/piante138/cespuglio_138_2.png', 880, 622)]
# dov'erano quelli della riva prima che il lago si allargasse (se sono ancora nei pezzi, via); i due sassolini chiari
# della spiaggetta a ponente non servono piu': ora c'e' l'orlo di sassi. Col disegno di Bru via anche il cespuglio
# sopra la spiaggia di sotto e i due sassi accanto all'uscita: li' ha disegnato i suoi massi
RIVA_VECCHIA = [('pezzi/pasto/fusi/masso_basso_4.png', 1004, 692),
                ('pezzi/pasto/fusi/sasso_4.png', 1100, 690),
                ('pezzi/piante138/cespuglio_138_7.png', 950, 396), ('pezzi/pasto/fusi/masso_basso_4.png', 928, 318),
                ('pezzi/piante138/cespuglio_138_2.png', 968, 600), ('pezzi/pasto/fusi/sasso_5.png', 944, 452),
                ('pezzi/pasto/fusi/sassolino_3.png', 938, 470), ('pezzi/pasto/fusi/masso_basso_4.png', 1012, 646),
                ('pezzi/pasto/fusi/sasso_4.png', 1104, 650),
                ('pezzi/pasto/fusi/sasso_5.png', 832, 452), ('pezzi/pasto/fusi/sassolino_3.png', 826, 470),
                # (col disegno 166 il masso col muschio davanti alla parete e' il suo)
                ('pezzi/ruscello/fusi/masso_muschio_8.png', 1056, 324)]


# i sassi nell'acqua della cascata: gli stessi sassi fusi, ma il contorno e' il blu piu' scuro del lago (non il verde
# del prato), l'erba ai piedi diventa l'acqua chiara che li bagna, e in cima a sinistra (la luce) il muschio dei massi
# della riva (masso_muschio_1): verde chiaro sopra, verde medio, due luci, sotto l'ombra del muschio
BAGNATI = {'pezzi/pianure/masso_bagnato.png': ('pezzi/pasto/fusi/sasso_2.png', True, True),
           # i sassi che sporgono dalla parete sui fianchi della cascata (l'acqua ci sbatte e li gira attorno): ai
           # piedi non hanno l'acqua ma l'ombra della roccia
           'pezzi/pianure/sporgenza_bagnata_1.png': ('pezzi/pasto/fusi/sassolino_3.png', True, False),
           'pezzi/pianure/sporgenza_bagnata_2.png': ('pezzi/pasto/fusi/sassolino_2.png', False, False)}
OMBRA_ROCCIA = (73, 106, 104)
CONTORNO_PRATO, CONTORNO_LAGO = (30, 84, 53), (46, 115, 162)
ERBA = [(59, 121, 67), (133, 194, 100), (93, 155, 85)]
ACQUA_CHIARA = (120, 196, 186)
MUSCHIO = [(209, 218, 123), (164, 189, 98), (109, 160, 103), (73, 106, 104)]   # luce, chiaro, medio, ombra


def sassi_bagnati():
    for dst, (src, muschio, in_acqua) in BAGNATI.items():
        a = np.asarray(Image.open(os.path.join(LIV, src)).convert('RGBA')).copy()
        H_, W_ = a.shape[:2]
        rgb = a[..., :3].astype(int)
        pieno = a[..., 3] > 0
        cont = pieno & np.all(rgb == CONTORNO_PRATO, -1)
        erba = pieno & np.any([np.all(rgb == e, -1) for e in ERBA], 0)
        a[cont, :3] = CONTORNO_LAGO
        a[erba, :3] = ACQUA_CHIARA if in_acqua else OMBRA_ROCCIA
        roccia = pieno & ~cont & ~erba
        ys, xs = np.nonzero(roccia)
        y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
        hh, ww = y1 - y0 + 1, x1 - x0 + 1
        for x in range(x0, x1 + 1):
            col = np.nonzero(roccia[:, x])[0]
            if not len(col):
                continue
            u = (x - x0) / float(max(1, ww - 1))
            # quanto scende il muschio: di piu' a sinistra, niente all'ultimo terzo a destra
            giu = int(round(hh * 0.42 * (1 - u / 0.72))) + (1 if _h(x, 41) < 0.4 else 0)
            if u > 0.72 or giu < 1 or not muschio:
                continue
            top = col[0]
            for k, y in enumerate(range(top, min(top + giu, y1 + 1))):
                if not roccia[y, x]:
                    break
                c = MUSCHIO[1] if k == 0 else MUSCHIO[2]
                if k == 0 and u < 0.35 and _h(x, 42) < 0.5:
                    c = MUSCHIO[0]
                a[y, x, :3] = c
            yo = top + giu
            if yo <= y1 and roccia[yo, x] and _h(x, 43) < 0.6:
                a[yo, x, :3] = MUSCHIO[3]
        Image.fromarray(a, 'RGBA').save(os.path.join(LIV, dst))
        with open(os.path.join(LIV, dst.replace('.png', '.json')), 'w') as f:
            json.dump({'piede': _piede(src)}, f)


def _piede(f):
    j = os.path.join(LIV, f.replace('.png', '.json'))
    if os.path.exists(j):
        return json.load(open(j))['piede']
    for z in ('comparsa', 'pasto', 'ruscello'):
        for p in json.load(open(os.path.join(LIV, z + '_pezzi.json'), encoding='utf-8'))['pezzi']:
            if p[0] == f:
                return [p[3], p[4]]
    raise KeyError(f)


N_CULLA, MS_CULLA = 40, 210


def culla(k, x, y, t):
    """come culla() della pagina: lo spostamento (dx, dy) della foglia k col mezzo in x, y, al tempo t (secondi)"""
    T = 4.2
    f = x * 0.03 + y * 0.045 + _h(k, 41) * 0.5
    sx = np.sin(2 * np.pi * t / T - f)
    sy = np.sin(2 * np.pi * t / (2 * T) - f * 1.3 + 1.1)
    return int(round(sx)), (1 if sy > 0.6 else 0)


def posa(C, via):
    """i pezzi della zona: via quelli nel lago o nella parete; le ninfee (fuse col contorno mezzo trasparente),
    i sassi e i cespugli sulla riva. C: la mappa col lago (per sapere dove), via: lago e parete"""
    R = rr
    sassi_bagnati()
    fp = os.path.join(LIV, 'albero_pezzi.json')
    pj = json.load(open(fp, encoding='utf-8'))
    tieni = []
    visti = set()
    della_riva = set(RIVA) | set(RIVA_VECCHIA)
    for p in pj['pezzi']:
        k = (p[0], int(p[1]), int(p[2]))
        if k in SPOSTA:
            p[1], p[2] = SPOSTA[k]
        x, y = int(p[1]), int(p[2])
        if 'cascat' in p[0] or 'lago' in p[0] or 'ninfee_bru' in p[0] or (p[0], x, y) in visti:      # e i doppioni
            continue
        if 0 <= y < via.shape[0] and 0 <= x < W and via[min(via.shape[0] - 1, y), x] and 'volante' not in p[0]:
            continue
        if (p[0], x, y) in della_riva or (x > 1100 and y > 600):      # la chioma finirebbe sul lago
            continue
        visti.add((p[0], x, y))
        tieni.append(p)
    for r in RIMESSI:
        if (r[0], r[1], r[2]) not in visti:
            visti.add((r[0], r[1], r[2]))
            tieni.append(list(r))
    # le ninfee: gli stessi gruppi del ruscello, coi colori e il contorno fuso di la' (i pezzi di ninfee_cullate,
    # ricomposti: il gruppo del loto e quello dei fiori)
    tav = np.asarray(Image.open(os.path.join(LIV, 'pezzi', 'ruscello', 'ninfee_cullate.png')).convert('RGBA'))
    cul = json.load(open(os.path.join(LIV, 'pezzi', 'ruscello', 'ninfee_cullate.json'), encoding='utf-8'))['pezzi']
    gruppi = []
    for scelta in (lambda q: q[1] < 370, lambda q: q[1] >= 370):
        qq = [q for q in cul if scelta(q)]
        gx0, gy0 = min(q[0] for q in qq), min(q[1] for q in qq)
        gx1, gy1 = max(q[0] + q[2] for q in qq), max(q[1] + q[3] for q in qq)
        gruppi.append((qq, gx0, gy0, gx1 - gx0, gy1 - gy0))
    # cullate come nel ruscello (Bru: "fai muovere le ninfee cosi' come abbiamo fatto sotto"): ogni foglia e ogni
    # fiore del gruppo un pixel in qua e in la' e ogni tanto giu', piano, le vicine quasi insieme; la stessa culla
    # della pagina (culla(): un giro ogni 4,2 secondi), qui a fotogrammi (il giro in giu' lungo il doppio, cosi' i
    # fotogrammi tornano uguali)
    an = {}
    suo = os.path.join(LIV, 'terreni', 'ninfee_bru.json')
    for d in (json.load(open(suo, encoding='utf-8')) if os.path.exists(suo) else []):
        # le sue ninfee (disegno 166, dal ricalco): ogni foglia e il fiore (l'ultimo, sopra) cullati a parte; il pezzo
        # ha un pixel di margine ai lati e sotto, dove la foglia si sposta
        k = d['k']
        spr = np.asarray(Image.open(os.path.join(LIV, 'terreni', 'ninfee_bru_%d.png' % k)).convert('RGBA'))
        fog = np.asarray(Image.open(os.path.join(LIV, 'terreni', 'ninfee_bru_%d_foglie.png' % k)))
        hh, ww = fog.shape
        nome = 'pezzi/pianure/ninfee_bru_%d.png' % k
        foglie = []
        for j in range(1, int(fog.max()) + 1):
            ys, xs = np.nonzero(fog == j)
            if len(ys):
                foglie.append((j, ys, xs, d['x0'] + xs.mean(), d['y0'] + ys.mean()))
        fot = []
        for f in range(N_CULLA):
            t = f * MS_CULLA / 1000.0
            a = np.zeros((hh + 1, ww + 2, 4), np.uint8)
            for (j, ys, xs, cx, cy) in foglie:
                dx, dy = culla(k * 100 + j, cx, cy, t)
                a[ys + dy, xs + 1 + dx] = spr[ys, xs]
            fot.append(a)
        Image.fromarray(fot[0], 'RGBA').save(os.path.join(LIV, nome))
        Image.fromarray(np.concatenate(fot, 1), 'RGBA').save(os.path.join(LIV, nome.replace('.png', '_fotogrammi.png')))
        px, py = (ww + 2) // 2, hh - 1
        tieni.append([nome, d['x0'] - 1 + px, d['y0'] + py, px, py])
        an[nome] = {'file': nome.replace('.png', '_fotogrammi.png'), 'n': N_CULLA, 'ms': MS_CULLA}
    for k, (n, fx, fy) in enumerate(NINFEE_LAGO if not an else []):
        qq, gx0, gy0, Wg, Hg = gruppi[0 if 'loto' in n else 1]
        nome = 'pezzi/pianure/ninfee_lago_%d.png' % k
        X0, Y0 = fx - Wg // 2, fy - (Hg - 1)           # dove sta il gruppo nella mappa
        fot = []
        for f in range(N_CULLA):
            t = f * MS_CULLA / 1000.0
            a = np.zeros((Hg + 1, Wg + 2, 4), np.uint8)
            for j, (x, y, w, h, ax) in enumerate(qq):
                dx, dy = culla(k * 100 + j, X0 + x - gx0 + w / 2.0, Y0 + y - gy0 + h / 2.0, t)
                sub = tav[:h, ax:ax + w]
                m = sub[..., 3] > 0
                a[y - gy0 + dy:y - gy0 + dy + h, x - gx0 + 1 + dx:x - gx0 + 1 + dx + w][m] = sub[m]
            fot.append(a)
        Image.fromarray(fot[0], 'RGBA').save(os.path.join(LIV, nome))
        Image.fromarray(np.concatenate(fot, 1), 'RGBA').save(os.path.join(LIV, nome.replace('.png', '_fotogrammi.png')))
        tieni.append([nome, fx, fy, Wg // 2 + 1, Hg - 1])
        an[nome] = {'file': nome.replace('.png', '_fotogrammi.png'), 'n': N_CULLA, 'ms': MS_CULLA}
    fz = os.path.join(LIV, 'albero.json')
    pz = json.load(open(fz, encoding='utf-8'))
    pz['animati'] = {kk: v for kk, v in pz['animati'].items() if 'ninfee_lago' not in kk and 'ninfee_bru' not in kk}
    pz['animati'].update(an)
    with open(fz, 'w', encoding='utf-8') as fo:
        json.dump(pz, fo, indent=1, ensure_ascii=False)
        fo.write('\n')
    for (f, x, y) in RIVA:
        px, py = _piede(f)
        tieni.append([f, x, y, px, py])
    pj['pezzi'] = tieni
    with open(fp, 'w', encoding='utf-8') as fo:
        json.dump(pj, fo, indent=1, ensure_ascii=False)
        fo.write('\n')


def cucitura():
    """la riga scura in verticale dove finiva il ripiano di prima (x attorno a RUPE_X0, sopra la parete), che prima la
    chioma del grande albero copriva: via, presa dal vicino a sinistra (solo le file di almeno due pixel scuri)"""
    fm = os.path.join(LIV, 'albero.png')
    C = np.asarray(Image.open(fm).convert('RGB')).astype(int)
    lum = C.sum(-1)
    tolti = 0
    for x in range(RUPE_X0 - 10, RUPE_X0 + 10):
        scuro = (lum[:CIMA, x] < lum[:CIMA, x - 1] - 30) & (lum[:CIMA, x] < lum[:CIMA, x + 1] - 30)
        fila = scuro & (np.r_[False, scuro[:-1]] | np.r_[scuro[1:], False])
        righe = np.nonzero(fila)[0]
        C[righe, x] = C[righe, x - 1]
        tolti += len(righe)
    Image.fromarray(C.astype(np.uint8)).save(fm)
    print('cucitura: tolti', tolti, 'pixel')


def _impronta(f):
    """l'ovale dei passi chiusi al piede di una cosa (mezza larghezza, mezza altezza), o None se non chiude"""
    n = os.path.basename(f)
    if any(k in n for k in ('lago', 'cascat', 'ninfee', 'sporgenza', 'bagnat', 'coniglio')):
        return None
    if 'albero_alto_grande' in n:
        return (18, 6)                                 # come albero_grande.py: si chiude solo il piede
    if 'slime' in n:
        return (11, 4)
    if 'volante' in n:
        return (18, 8)                                 # come sassi_volanti.py
    w, h = Image.open(os.path.join(LIV, f)).size
    return rr.impronta(n, w, h)


# il tronco del grande albero (Bru, 165: "il personaggio non dovrebbe riuscire a trapassare l'albero nella zona indicata
# in foto, dovrebbe sbatterci se arriva da dietro"): il tronco a S sotto il ramo che va a ponente, cioe' la curva bassa
# fino alle radici e il pezzo che sale a levante fino al ramo, non si attraversa. Nel disegno dell'albero (317 x 276):
# il legno (rosso piu' del verde: tronco, radici, i fiori sul tronco; non le liane che pendono) sotto il ramo (TRONCO),
# nel pezzo a levante accanto al ramo (TRONCO_LEVANTE) e le radici a ponente (RADICI); e sotto la curva fino alla riga
# del piede (chi stesse li', davanti alla curva, verrebbe disegnato dietro l'albero). Piu' largo di TRONCO_MARGINE
# (ai lati, sopra e sotto) per i piedi di Lei. Il ramo e la chioma restano sopra la testa: dietro si passa, fino alla
# grotta
TRONCO = (138, 193, 251, 276)            # x0, y0, x1, y1 (esclusi), nel disegno
TRONCO_LEVANTE = (205, 158, 251, 193)
RADICI = (104, 255, 138, 276)
TRONCO_MARGINE = (5, 3)


def tronco_grande(H, W):
    """dove il tronco del grande albero chiude i passi, nella scena"""
    pz = json.load(open(os.path.join(LIV, 'albero_pezzi.json'), encoding='utf-8'))['pezzi']
    p = next(q for q in pz if 'albero_alto_grande' in q[0])
    A = np.asarray(Image.open(os.path.join(LIV, p[0])).convert('RGBA')).astype(int)
    h, w = A.shape[:2]
    legno = (A[..., 3] > 0) & (A[..., 0] > A[..., 1])
    m = np.zeros((h, w), bool)
    for x0, y0, x1, y1 in (TRONCO, TRONCO_LEVANTE, RADICI):
        m[y0:y1, x0:x1] |= legno[y0:y1, x0:x1]
    for x in range(TRONCO[0], TRONCO[2]):
        ys = np.nonzero(m[:, x])[0]
        if len(ys):
            m[ys.max():h, x] = True                  # sotto la curva, fino alla riga del piede
    mx, my = TRONCO_MARGINE
    g = m.copy()
    for d in range(1, mx + 1):
        g[:, d:] |= m[:, :-d]
        g[:, :-d] |= m[:, d:]
    m = g.copy()
    for d in range(1, my + 1):
        g[d:] |= m[:-d]
        g[:-d] |= m[d:]
    out = np.zeros((H, W), bool)
    x0, y0 = int(p[1] - p[3]), int(p[2] - p[4])
    ya, yb, xa, xb = max(0, y0), min(H, y0 + h), max(0, x0), min(W, x0 + w)
    out[ya:yb, xa:xb] = g[ya - y0:yb - y0, xa - x0:xb - x0]
    return out


def chiudi_tronco():
    """chiude i passi della scena di adesso sul tronco del grande albero (senza rifarli da capo)"""
    pj = json.load(open(os.path.join(LIV, 'albero.json'), encoding='utf-8'))
    fp = os.path.join(LIV, pj['passi'])
    a = np.asarray(Image.open(fp).convert('RGBA')).copy()
    m = tronco_grande(*a.shape[:2])
    prima = int((a[..., 3] > 0).sum())
    a[m] = 0
    Image.fromarray(a, 'RGBA').save(fp)
    print('tronco del grande albero: chiusi', prima - int((a[..., 3] > 0).sum()), 'pixel di passi')


def rifai_passi(chiusi):
    """i passi della scena da capo (le cose si sono spostate: le impronte le seguono): quelli della mappa di base
    (OMBRE_DA) senza le impronte delle cose di allora (le isole chiuse in mezzo al prato) e senza il torrente di allora,
    sotto la parete fin su al suo piede dritto; poi le impronte delle cose di adesso e 'chiusi' (l'acqua e la parete,
    un pixel in piu')"""
    import io
    import subprocess
    import acque
    import torrente_albero as ta

    def da_git(nome):
        r = subprocess.run(['git', '-C', rr.REPO if hasattr(rr, 'REPO') else os.path.join(QUI, '..', '..'), 'show',
                            '%s:art/livelli/%s' % (ta.OMBRE_DA, nome)], capture_output=True, check=True)
        return Image.open(io.BytesIO(r.stdout))
    base = np.asarray(da_git('albero_passi.png').convert('RGBA'))[..., 3] > 0
    H = base.shape[0]
    yy, xx = np.mgrid[0:H, 0:W]
    chiuso = ~base
    bordo = np.zeros((H, W), bool)
    bordo[0], bordo[-1], bordo[:, 0], bordo[:, -1] = True, True, True, True
    grandi = acque._ricostruisci(chiuso & bordo, chiuso)
    ok = base | (chiuso & ~grandi)
    C0 = np.asarray(da_git('albero.png').convert('RGB')).astype(int)
    ok |= ta._acqua(C0) & (yy >= 300) & (xx >= 22) & (xx < W - 22)
    ok[CIMA + FACCIA:CIMA + FACCIA + 22, RUPE_X0:W - 22] = True
    pz = json.load(open(os.path.join(LIV, 'albero_pezzi.json'), encoding='utf-8'))['pezzi']
    for (f, fx, fy, px, py) in pz:
        imp = _impronta(f)
        if imp and imp[0] > 0:
            ok &= ((xx - fx) / float(imp[0])) ** 2 + ((yy - fy) / float(imp[1])) ** 2 > 1
    ok &= ~acque._entro(chiusi, 1)
    massi = massi_bru()
    if massi is not None:
        ok &= ~massi
    ok &= ~tronco_grande(H, W)                       # il tronco del grande albero non si attraversa
    out = np.zeros((H, W, 4), np.uint8)
    out[ok] = 255
    pj = json.load(open(os.path.join(LIV, 'albero.json'), encoding='utf-8'))
    Image.fromarray(out, 'RGBA').save(os.path.join(LIV, pj['passi']))
    print('passi rifatti: si cammina su', int(ok.sum()), 'pixel')


# l'acqua che lambisce la riva (Bru: "can we add a little animation of washing shore?"): sulla sua spiaggia l'onda sale
# sulla sabbia col filo di schiuma davanti e un velo d'acqua dietro, poi torna giu' e lascia la sabbia bagnata, che si
# asciuga; lungo la riva l'onda arriva un poco dopo l'altra (corre lungo la spiaggia), e arriva piu' o meno in su. Ai
# sassi fuori dall'acqua (quelli col suo filo di schiuma) ogni tanto l'acqua sbatte: un giro di schiuma piu' largo.
# I colori sono i suoi, dalla mappa: la schiuma, l'acqua bassa sulla sabbia, la sabbia bagnata (la piu' scura delle
# sue sabbie vicino all'acqua)
RIVA_LUCI = 'pezzi/pianure/lago_luci_riva.png'
N_RIVA, MS_RIVA = 48, 100       # 4,8 secondi: un'onda
ONDA_RIVA = {'su': 0.30, 'giu': 0.85, 'corre': 360.0, 'sassi': 300.0}


def _passi(sorg, dentro, n):
    """quanti passi (quattro vicini) da sorg, dentro 'dentro', fino a n (0: non raggiunto, o sorg)"""
    d = np.zeros(sorg.shape, int)
    cur, vis = sorg.copy(), sorg.copy()
    for k in range(1, n + 1):
        P = np.pad(cur, 1)
        cur = (P[:-2, 1:-1] | P[2:, 1:-1] | P[1:-1, :-2] | P[1:-1, 2:]) & dentro & ~vis
        d[cur] = k
        vis |= cur
    return d


def riva_viva(img, n=N_RIVA):
    """i fotogrammi (RGBA, il riquadro della riva) dell'acqua che lambisce la spiaggia e sbatte sui sassi, e l'angolo"""
    import acque
    import ricalco_bru as rb
    K_ = rb.K
    LUM_ = np.array([0.299, 0.587, 0.114])
    cl = np.asarray(Image.open(LAGO_BRU_CLASSI))
    H, W_ = cl.shape
    Y, X = np.mgrid[0:H, 0:W_]
    sotto = Y >= CIMA + FACCIA + 10                      # il lago (non il fiume sopra la rupe)
    S = (cl == K_['sabbia']) & sotto
    acq = np.isin(cl, [K_['acqua'], K_['schiuma'], K_['bassa']]) & sotto
    semi = np.zeros_like(acq)
    semi[500, 1100] = True                               # (nel mezzo del lago)
    acq = rb._raggiunti(acq, semi)                       # solo il lago, non i pixel scuri del prato presi per acqua
    sl = _passi(acq, S, 5)                               # sulla sabbia: 1 la prima fila asciutta
    sw = _passi(S, acq, 3)                               # nell'acqua: 1 la prima fila (il suo filo di schiuma)
    s = np.where(sl > 0, sl, np.where(sw > 0, 1 - sw, -99))
    spiaggia = s > -99
    sr = _passi((cl == K_['pietra']) & sotto, acq & ~spiaggia, 2)
    sr = (sr == 2) & acque._entro((cl == K_['schiuma']) & (sr == 1), 1.5)

    def colori(q):
        return np.unique(img[q].reshape(-1, 3), axis=0, return_counts=True)
    v, c = colori((cl == K_['schiuma']) & (sw == 1))
    v = v[np.argsort(-(v @ LUM_))]
    schiuma, schiuma2 = v[0], v[min(1, len(v) - 1)]
    v, c = colori((cl == K_['bassa']) & (sw >= 1))
    ch = (v @ LUM_) > 120
    velo = v[ch][c[ch].argmax()] if ch.any() else schiuma2
    v, c = colori(S & (sl <= 3))
    top = np.argsort(-c)[:5]
    bagnata = v[top[np.argmin(v[top] @ LUM_)]]
    u = (X + Y).astype(float)                            # lungo la riva (dall'alto a sinistra al basso a destra)
    P = np.rint(2.6 + np.sin(u / 53.0 + 0.7)).astype(int)            # fin dove arriva l'onda: 2..4 pixel
    off = 0.15 * np.sin(u / 37.0) + 0.1 * np.sin(u / 23.0 + 1.3)
    hg = np.array([[_h(i, j, 91) for i in range(W_ // 12 + 1)] for j in range(H // 12 + 1)])
    hr = hg[Y // 12, X // 12]                            # (ogni sasso il suo momento, a celle di 12 pixel)
    ys, xs = np.nonzero(spiaggia | sr)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    O = ONDA_RIVA
    fot = []
    for f in range(n):
        t = f / float(n)
        ph = (t - u / O['corre'] + off) % 1.0
        # la cresta sale in fretta (da un pixel sotto il filo a P sulla sabbia) e torna giu' piano
        e = np.where(ph < O['su'], -1 + (P + 1) * (1 - (1 - ph / O['su']) ** 2),
                     np.where(ph < O['giu'], P - (P + 1) * ((ph - O['su']) / (O['giu'] - O['su'])) ** 2, -1.0))
        bagnato = np.where(ph < O['su'], 0.0, np.where(ph < 0.6, P, P * (1 - (ph - 0.6) / 0.4)))
        a = np.zeros((H, W_, 4), np.uint8)

        def metti(q, col):
            a[q, :3] = col
            a[q, 3] = 255
        fronte = spiaggia & (s <= e) & (s > e - 1)
        dietro = spiaggia & (ph > 0.18) & (ph < 0.42) & (s <= e - 1) & (s > e - 2)
        metti(spiaggia & (s > e) & ((s <= bagnato) | (s <= 0)), bagnata)
        metti(spiaggia & (s >= 1) & (s <= e - 1) & ~dietro, velo)
        metti(dietro, schiuma2)
        metti(fronte, schiuma)
        phr = (t - u / O['sassi'] + hr) % 1.0
        metti(sr & (phr < 0.08), schiuma)
        metti(sr & (phr >= 0.08) & (phr < 0.16), schiuma2)
        fot.append(a[y0:y1, x0:x1])
    return fot, (int(x0), int(y0))


def posa_luci():
    """le luci del lago, dalla mappa fatta: un pezzo a fotogrammi, sotto tutti gli altri (il piede in cima); e l'acqua
    che lambisce la riva (riva_viva), un altro pezzo uguale"""
    img = np.asarray(Image.open(os.path.join(LIV, 'albero.png')).convert('RGB')).astype(int)
    fot, (x0, y0) = luci(img)
    nome = os.path.join(LIV, LUCI_LAGO)
    rr._salva(fot[0], nome)
    rr._salva(np.concatenate(fot, 1), nome.replace('.png', '_fotogrammi.png'))
    nuovi = [[LUCI_LAGO, x0, y0, 0, 0]]
    if os.path.exists(LAGO_BRU_CLASSI):
        fr, (rx0, ry0) = riva_viva(img)
        nome = os.path.join(LIV, RIVA_LUCI)
        rr._salva(fr[0], nome)
        rr._salva(np.concatenate(fr, 1), nome.replace('.png', '_fotogrammi.png'))
        nuovi.append([RIVA_LUCI, rx0, ry0, 0, 0])
    fp = os.path.join(LIV, 'albero_pezzi.json')
    pj = json.load(open(fp, encoding='utf-8'))
    pj['pezzi'] = [p for p in pj['pezzi'] if p[0] not in (LUCI_LAGO, RIVA_LUCI)] + nuovi
    with open(fp, 'w', encoding='utf-8') as fo:
        json.dump(pj, fo, indent=1, ensure_ascii=False)
        fo.write('\n')
    fz = os.path.join(LIV, 'albero.json')
    pz = json.load(open(fz, encoding='utf-8'))
    pz['animati'][LUCI_LAGO] = {'file': LUCI_LAGO.replace('.png', '_fotogrammi.png'), 'n': N_LUCI, 'ms': MS_LUCI}
    if len(nuovi) > 1:
        pz['animati'][RIVA_LUCI] = {'file': RIVA_LUCI.replace('.png', '_fotogrammi.png'), 'n': N_RIVA, 'ms': MS_RIVA}
    with open(fz, 'w', encoding='utf-8') as fo:
        json.dump(pz, fo, indent=1, ensure_ascii=False)
        fo.write('\n')
