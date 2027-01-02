"""Lei: via le righe ripetute o tolte nelle animazioni (Bru: "noto che sbagli molto mettendo righe di pixel in piu o meno",
poi "possiamo risolvere questi difetti?"). Prima, quando il corpo saliva di un pixel, la coscia si allungava ripetendo una
riga di pelle; adesso l'orlo e le gambe stanno fermi e il pixel in piu' si perde in una piega del pantaloncino scuro,
disegnata (attesa di fronte, di spalle e di lato, sonno, posa JoJo). Nel rialzo i fotogrammi schiacciati perdevano due o
quattro righe: 13 e 18 adesso hanno la testa intera che scende davanti al corpo, 23 e 24 le ginocchia piegate del salto.
Nella corda la striscia di pelle sotto il corpetto raddoppiava quando stacca (3) e spariva quando atterra (8).
Tocca solo quei fotogrammi e quei pixel (il resto sono ritocchi di Bru); rifarlo non cambia niente.
uso: righe_giuste.py   (dopo gli script che rifanno quei fogli, e dopo un'importazione dall'editor che li riporta indietro)"""
import os

import numpy as np
from PIL import Image

LEI = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lei_chibi')
TONI = {'S': (6, 7, 15), 'F': (22, 37, 52), 'G': (49, 59, 70), 'H': (69, 79, 85),                # stoffa e lattice scuri
        'V': (127, 86, 89), 'Q': (160, 114, 107), 'R': (185, 145, 108),                          # pelle
        'l': (148, 136, 190), 'v': (114, 91, 145), 'u': (87, 66, 125), 'j': (74, 26, 52)}         # il corpetto viola


def leggi(nome):
    return np.asarray(Image.open(os.path.join(LEI, nome + '.png')).convert('RGBA')).copy()


def scrivi(nome, a):
    Image.fromarray(a).save(os.path.join(LEI, nome + '.png'))


def fot(a, w, n):
    """il fotogramma n (da 1), una vista: scriverci dentro cambia il foglio"""
    return a[:, (n - 1) * w:n * w]


def riga(f, y, x, testo):
    for i, c in enumerate(testo):
        if c == ' ': continue
        f[y, x + i] = (0, 0, 0, 0) if c == '.' else TONI[c] + (255,)


def attese():
    a = leggi('davanti_attesa'); uno = fot(a, 40, 1).copy()
    for n in (2, 3, 4):                               # la gamba a sinistra sta ferma; quella a destra sale col tallone (la GIF di Bru)
        f = fot(a, 40, n); f[59:64, 12:20] = uno[59:64, 12:20]; riga(f, 58, 12, 'SGHHGFFG')
    scrivi('davanti_attesa', a)

    a = leggi('dietro_attesa'); uno = fot(a, 40, 1).copy()
    for n in (2, 3, 4):
        f = fot(a, 40, n); f[64:68, 12:28] = uno[64:68, 12:28]; riga(f, 63, 12, 'SSSGGFFFFFGGSSS.')
    scrivi('dietro_attesa', a)

    for nome, x0, x1, piega in (('lato_attesa', 19, 29, 'SFFGFFSFFS'), ('lato_sinistro_attesa', 11, 21, 'SFFSFFGFFS')):
        a = leggi(nome); uno = fot(a, 40, 1).copy()
        for n in (2, 3, 4):
            f = fot(a, 40, n); f[63:68, x0:x1] = uno[63:68, x0:x1]; riga(f, 62, x0, piega)
        scrivi(nome, a)

    a = leggi('davanti_dorme'); uno = fot(a, 40, 1).copy()
    for n in (7, 8, 9, 10):                           # la fibbia a destra sale intera col corpo
        f = fot(a, 40, n); f[59:64, 12:24] = uno[59:64, 12:24]; f[61:64, 24:28] = uno[61:64, 24:28]
        riga(f, 58, 12, 'SGHHGFFGGGGG'); riga(f, 60, 24, 'SSQV')
    scrivi('davanti_dorme', a)


def posa_chiave(nome, y, x):
    k = leggi(nome); f = np.zeros((76, 64, 4), np.uint8); f[y:y + k.shape[0], x:x + k.shape[1]] = k
    return f


def scende(f, testa, giu=2):
    """la testa intera piu' bassa, davanti al corpo che sta fermo: lo copre, non lo schiaccia"""
    b = f.copy(); b[testa] = 0
    ys, xs = np.nonzero(testa & (f[..., 3] > 0)); b[ys + giu, xs] = f[ys, xs]
    return b


def rialzo():
    a = leggi('davanti_rialzo'); s = leggi('davanti_salto')
    k = posa_chiave('rialzo_carponi', 13, 10)
    testa = np.zeros(k.shape[:2], bool); testa[:52] = True           # il viso e i capelli, con le ciocche ai lati
    for y, destra in ((52, 36), (53, 33), (54, 33), (55, 33)): testa[y, :destra] = True
    for y, x0, x1 in ((52, 39, 42), (53, 36, 40), (54, 36, 40), (55, 36, 39), (56, 35, 38), (57, 35, 38), (58, 35, 37), (59, 36, 37), (60, 36, 37)):
        testa[y, x0:x1] = True; testa[y, :20] |= y > 55
    fot(a, 64, 13)[:] = scende(k, testa)
    k = posa_chiave('rialzo_in_ginocchio', 10, 9)                    # il guanto sta sulla testa: scende con lei
    testa = np.zeros(k.shape[:2], bool); testa[:51] = True
    for y in (51, 52): testa[y, :23] = True; testa[y, 39:43] = True
    fot(a, 64, 18)[:] = scende(k, testa)
    # si alza: il corpo intero piu' basso e le ginocchia piegate che si toccano, come quando atterra dal salto
    su = fot(a, 64, 25).copy(); g = fot(s, 64, 3)
    for n, corpo, righe in ((23, 3, (74, 75, 76, 77, 78, 79, 81, 82, 83, 84)), (24, 2, range(74, 85))):
        f = np.zeros_like(su); f[corpo:62 + corpo] = su[:62]
        mani = su[62:66].copy(); mani[:, 24:40] = 0; m = mani[..., 3] > 0; f[62 + corpo:66 + corpo][m] = mani[m]
        for i, r in enumerate(righe): f[62 + corpo + i, 22:42] = g[r, 22:42]
        fot(a, 64, n)[:] = scende(f, np.arange(76)[:, None] + np.zeros((1, 64), int) < 47 + corpo, 1) if n == 23 else f
    scrivi('davanti_rialzo', a)


def corda():
    """la pancia si allunga e si accorcia nella stoffa del corpetto, ridisegnata; la pelle sotto resta di una riga"""
    a = leggi('davanti_corda')
    f = fot(a, 64, 3); riga(f, 58, 26, 'uvuHvvvvvu..'); riga(f, 59, 26, 'uuuHuuuvuuV.')
    f = fot(a, 64, 8); riga(f, 63, 26, 'uvuHlllvvuV.'); riga(f, 64, 26, 'jRRRRRRRRQuS')
    scrivi('davanti_corda', a)


if __name__ == '__main__':
    attese()
    rialzo()
    corda()
